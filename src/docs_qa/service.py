"""Index + answerer wired together, plus the FastAPI app.

uvicorn docs_qa.service:app --reload --app-dir src
"""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .answer import Answerer
from .llm import OpenAICompatible
from .retrievers import BM25, CharNgram, Dense, Hybrid
from .text import Chunk, chunk_document


class Doc(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class KnowledgeBase:
    def __init__(self, llm: OpenAICompatible | None = None, use_dense: bool = False) -> None:
        self.llm = llm
        self.use_dense = use_dense
        self.docs: dict[str, Doc] = {}
        self.chunks: dict[str, Chunk] = {}
        self.answerer: Answerer | None = None

    def add(self, docs: list[Doc]) -> int:
        for d in docs:
            self.docs[d.id] = d  # re-ingesting a doc id replaces it
        self._rebuild()
        return len(self.chunks)

    def _rebuild(self) -> None:
        chunks = [c for d in self.docs.values() for c in chunk_document(d.id, d.title, d.body)]
        parts = [BM25(), CharNgram()]
        if self.use_dense and self.llm is not None:
            parts.append(Dense(self.llm))
        retriever = Hybrid(parts)
        retriever.index(chunks)
        self.chunks = {c.id: c for c in chunks}
        self.answerer = Answerer(retriever, self.chunks, llm=self.llm)


app = FastAPI(title="docs-qa", version="0.1.0")
_kb: KnowledgeBase | None = None


def kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        has_key = bool(os.getenv("LLM_API_KEY") or os.getenv("LLM_BASE_URL"))
        llm = OpenAICompatible() if has_key else None
        _kb = KnowledgeBase(llm, use_dense=has_key and os.getenv("USE_DENSE", "1") == "1")
    return _kb


def set_kb(value: KnowledgeBase | None) -> None:
    global _kb
    _kb = value


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "docs": len(kb().docs), "chunks": len(kb().chunks)}


@app.post("/documents")
def ingest(docs: list[Doc]) -> dict:
    if not docs:
        raise HTTPException(400, "no documents")
    n_chunks = kb().add(docs)
    return {"docs": len(kb().docs), "chunks": n_chunks}


@app.post("/ask")
def ask(q: Question) -> dict:
    if kb().answerer is None:
        raise HTTPException(409, "no documents ingested yet")
    a = kb().answerer.ask(q.question)
    return {"answer": a.text, "citations": a.citations, "abstained": a.abstained, "sources": a.sources}
