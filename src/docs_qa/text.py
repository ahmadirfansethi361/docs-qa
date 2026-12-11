"""Tokenising and chunking."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_WORD = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from has have how i if in is it its my of on or our "
    "the their there this to was we what when where which who why will with you your".split()
)


def tokens(text: str) -> list[str]:
    return [_stem(t) for t in _WORD.findall(text.lower()) if t not in STOPWORDS]


def _stem(t: str) -> str:
    """Very light suffix stripping. Enough to match 'refunds' with 'refund'."""
    for suf in ("ing", "ed", "es", "s"):
        if len(t) > len(suf) + 2 and t.endswith(suf):
            return t[: -len(suf)]
    return t


@dataclass
class Chunk:
    id: str
    doc_id: str
    title: str
    text: str
    meta: dict = field(default_factory=dict)


def chunk_document(doc_id: str, title: str, body: str, max_words: int = 120, overlap: int = 1) -> list[Chunk]:
    """Split on sentences, pack into ~max_words chunks, overlap by N sentences.

    The title is prefixed to every chunk so a chunk retrieved on its own still
    says what it is about.
    """
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body.strip()) if s.strip()]
    chunks: list[Chunk] = []
    buf: list[str] = []
    for s in sentences:
        if buf and sum(len(x.split()) for x in buf) + len(s.split()) > max_words:
            chunks.append(_mk(doc_id, title, buf, len(chunks)))
            buf = buf[-overlap:] if overlap else []
        buf.append(s)
    if buf:
        chunks.append(_mk(doc_id, title, buf, len(chunks)))
    return chunks


def _mk(doc_id: str, title: str, sents: list[str], i: int) -> Chunk:
    return Chunk(id=f"{doc_id}#{i}", doc_id=doc_id, title=title, text=f"{title}. " + " ".join(sents))
