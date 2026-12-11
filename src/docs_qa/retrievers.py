"""Retrievers that share one interface: search(query, k) -> [(chunk_id, score)].

- BM25: classic keyword ranking. Strong on exact terms, IDs, error codes.
- CharNgram: TF-IDF over character 3-5 grams. Survives typos and word forms.
- Dense: embeddings from any OpenAI-compatible endpoint. Handles paraphrase.
- Hybrid: Reciprocal Rank Fusion of any of the above. Robust to score scales.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from typing import Protocol

import numpy as np

from .text import Chunk, tokens

Hits = list[tuple[str, float]]


class Retriever(Protocol):
    name: str

    def index(self, chunks: Sequence[Chunk]) -> None: ...
    def search(self, query: str, k: int = 5) -> Hits: ...


class BM25:
    name = "bm25"

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.ids = [c.id for c in chunks]
        self.tf = [Counter(tokens(c.text)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / max(len(self.len), 1)
        df: Counter = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}
        self.postings: dict[str, list[int]] = defaultdict(list)
        for i, t in enumerate(self.tf):
            for w in t:
                self.postings[w].append(i)

    def search(self, query: str, k: int = 5) -> Hits:
        scores: dict[int, float] = defaultdict(float)
        for w in set(tokens(query)):
            idf = self.idf.get(w)
            if idf is None:
                continue
            for i in self.postings[w]:
                f = self.tf[i][w]
                denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
                scores[i] += idf * f * (self.k1 + 1) / denom
        top = sorted(scores.items(), key=lambda x: -x[1])[:k]
        return [(self.ids[i], s) for i, s in top]


class CharNgram:
    name = "char_ngram"

    def __init__(self, n_min: int = 3, n_max: int = 5) -> None:
        self.n_min, self.n_max = n_min, n_max

    def _grams(self, text: str) -> Counter:
        t = " " + " ".join(tokens(text)) + " "
        return Counter(t[i : i + n] for n in range(self.n_min, self.n_max + 1) for i in range(len(t) - n + 1))

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.ids = [c.id for c in chunks]
        grams = [self._grams(c.text) for c in chunks]
        df: Counter = Counter()
        for g in grams:
            df.update(g.keys())
        n = len(chunks)
        self.idf = {g: math.log((1 + n) / (1 + d)) + 1 for g, d in df.items()}
        self.vecs = [self._weigh(g) for g in grams]

    def _weigh(self, g: Counter) -> dict[str, float]:
        v = {k: (1 + math.log(c)) * self.idf.get(k, 0.0) for k, c in g.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {k: x / norm for k, x in v.items()}

    def search(self, query: str, k: int = 5) -> Hits:
        q = self._weigh(self._grams(query))
        scores = [(self.ids[i], sum(w * v.get(g, 0.0) for g, w in q.items())) for i, v in enumerate(self.vecs)]
        return sorted(scores, key=lambda x: -x[1])[:k]


class Dense:
    name = "dense"

    def __init__(self, embedder) -> None:
        self.embedder = embedder

    def index(self, chunks: Sequence[Chunk]) -> None:
        self.ids = [c.id for c in chunks]
        m = np.asarray(self.embedder.embed([c.text for c in chunks]), dtype=np.float32)
        self.m = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9)

    def search(self, query: str, k: int = 5) -> Hits:
        q = np.asarray(self.embedder.embed([query])[0], dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-9
        s = self.m @ q
        top = np.argsort(-s)[:k]
        return [(self.ids[i], float(s[i])) for i in top]


class Hybrid:
    """Reciprocal Rank Fusion: score = sum(1 / (rrf_k + rank)).

    Uses ranks, not raw scores, so BM25 scores (0..30) and cosine (0..1)
    can be fused without tuning a weight per corpus.
    """

    def __init__(self, retrievers: Sequence[Retriever], rrf_k: int = 60, depth: int = 50) -> None:
        self.retrievers = list(retrievers)
        self.rrf_k, self.depth = rrf_k, depth
        self.name = "hybrid(" + "+".join(r.name for r in retrievers) + ")"

    def index(self, chunks: Sequence[Chunk]) -> None:
        for r in self.retrievers:
            r.index(chunks)

    def search(self, query: str, k: int = 5) -> Hits:
        fused: dict[str, float] = defaultdict(float)
        for r in self.retrievers:
            for rank, (cid, _) in enumerate(r.search(query, self.depth), start=1):
                fused[cid] += 1.0 / (self.rrf_k + rank)
        return sorted(fused.items(), key=lambda x: -x[1])[:k]
