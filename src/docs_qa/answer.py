"""Grounded answering with citations and abstention.

Rules the pipeline enforces in code, not just in the prompt:
- If retrieval confidence is low, abstain before calling the model.
- Every citation in the answer must point at a chunk we actually retrieved.
- An answer with no valid citation is converted into an abstention.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .retrievers import Retriever
from .text import Chunk, tokens

ABSTAIN = "I don't know based on the provided documents."

SYSTEM = """Answer the question using only the numbered sources.
Cite every claim with its source number in square brackets, e.g. [2].
If the sources do not contain the answer, reply exactly: I don't know based on the provided documents.
Be concise: one to three sentences."""


@dataclass
class Answer:
    text: str
    citations: list[str]
    sources: list[dict] = field(default_factory=list)
    abstained: bool = False


class Answerer:
    def __init__(self, retriever: Retriever, chunks: dict[str, Chunk], llm=None, k: int = 4, min_overlap: float = 0.2):
        self.retriever, self.chunks, self.llm = retriever, chunks, llm
        self.k, self.min_overlap = k, min_overlap

    def coverage(self, question: str, chunk: Chunk) -> float:
        """Share of question terms present in the chunk. Cheap pre-model abstention signal."""
        q = set(tokens(question))
        return len(q & set(tokens(chunk.text))) / max(len(q), 1)

    def ask(self, question: str) -> Answer:
        hits = self.retriever.search(question, self.k)
        top = [self.chunks[cid] for cid, _ in hits]
        sources = [{"n": i + 1, "id": c.id, "title": c.title, "text": c.text} for i, c in enumerate(top)]
        if not top or max(self.coverage(question, c) for c in top) < self.min_overlap:
            return Answer(ABSTAIN, [], sources, abstained=True)

        if self.llm is None:
            return self._extractive(question, top, sources)

        ctx = "\n\n".join(f"[{s['n']}] {s['text']}" for s in sources)
        raw = self.llm.chat(SYSTEM, f"Sources:\n{ctx}\n\nQuestion: {question}")
        nums = {int(n) for n in re.findall(r"\[(\d+)\]", raw)}
        valid = [sources[n - 1]["id"] for n in sorted(nums) if 1 <= n <= len(sources)]
        if ABSTAIN.lower()[:20] in raw.lower() or not valid:
            return Answer(ABSTAIN, [], sources, abstained=True)
        return Answer(raw.strip(), valid, sources)

    def _extractive(self, question: str, top: list[Chunk], sources: list[dict]) -> Answer:
        """No-LLM fallback: return the best matching sentence from the top chunks."""
        q = set(tokens(question))
        best = max(
            ((len(q & set(tokens(s))), i, s) for i, c in enumerate(top) for s in re.split(r"(?<=[.!?])\s+", c.text)),
            key=lambda x: (x[0], -x[1]),
        )
        return Answer(f"{best[2]} [{best[1] + 1}]", [top[best[1]].id], sources)
