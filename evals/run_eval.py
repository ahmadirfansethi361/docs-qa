"""Retrieval and abstention eval.

python evals/run_eval.py                     # BM25, char n-gram, hybrid (offline)
LLM_API_KEY=... python evals/run_eval.py --dense   # adds embeddings and dense hybrids
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

from kb import DOCS, QUESTIONS  # noqa: E402

from docs_qa.answer import Answerer  # noqa: E402
from docs_qa.retrievers import BM25, CharNgram, Dense, Hybrid  # noqa: E402
from docs_qa.text import chunk_document  # noqa: E402

STYLES = ["exact", "paraphrase", "typo"]


def retrieval_metrics(retriever, chunks_by_id, k: int = 5) -> dict:
    per_style: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for q, gold, style in QUESTIONS:
        if gold is None:
            continue
        hits = retriever.search(q, k)
        docs = [chunks_by_id[cid].doc_id for cid, _ in hits]
        rank = docs.index(gold) + 1 if gold in docs else 0
        per_style[style].append((int(rank == 1), 1.0 / rank if rank else 0.0, int(rank > 0)))
    out = {}
    for style in STYLES + ["all"]:
        rows = [r for s in STYLES for r in per_style[s]] if style == "all" else per_style[style]
        n = len(rows)
        out[style] = {
            "hit@1": sum(r[0] for r in rows) / n,
            "mrr": sum(r[1] for r in rows) / n,
            f"recall@{k}": sum(r[2] for r in rows) / n,
        }
    return out


def abstention_metrics(answerer: Answerer) -> dict:
    ans_ok = unans_ok = n_ans = n_unans = 0
    for q, gold, _ in QUESTIONS:
        a = answerer.ask(q)
        if gold is None:
            n_unans += 1
            unans_ok += a.abstained
        else:
            n_ans += 1
            ans_ok += (not a.abstained) and any(c.split("#")[0] == gold for c in a.citations)
    return {"answered_with_correct_citation": ans_ok / n_ans, "correctly_abstained": unans_ok / n_unans}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dense", action="store_true", help="include embeddings (needs LLM_API_KEY)")
    p.add_argument("--k", type=int, default=5)
    a = p.parse_args()

    chunks = [c for d in DOCS for c in chunk_document(*d)]
    by_id = {c.id: c for c in chunks}
    candidates = [BM25(), CharNgram(), Hybrid([BM25(), CharNgram()])]
    if a.dense:
        from docs_qa.llm import OpenAICompatible

        llm = OpenAICompatible()
        candidates += [Dense(llm), Hybrid([BM25(), Dense(llm)]), Hybrid([BM25(), CharNgram(), Dense(llm)])]

    n_q = sum(1 for q in QUESTIONS if q[1])
    print(f"docs={len(DOCS)} chunks={len(chunks)} answerable={n_q} unanswerable={len(QUESTIONS) - n_q}\n")
    print(f"| retriever | hit@1 | MRR | recall@{a.k} | hit@1 exact | hit@1 paraphrase | hit@1 typo |")
    print("|---|---|---|---|---|---|---|")
    best = None
    for r in candidates:
        r.index(chunks)
        m = retrieval_metrics(r, by_id, a.k)
        print(
            f"| {r.name} | {m['all']['hit@1']:.1%} | {m['all']['mrr']:.3f} | {m['all'][f'recall@{a.k}']:.1%} "
            f"| {m['exact']['hit@1']:.1%} | {m['paraphrase']['hit@1']:.1%} | {m['typo']['hit@1']:.1%} |"
        )
        if best is None or m["all"]["mrr"] > best[1]:
            best = (r, m["all"]["mrr"])

    print(f"\nabstention threshold sweep with {best[0].name} (extractive answerer, no LLM):\n")
    print("| min term coverage | answerable: correct citation | unanswerable: refused |")
    print("|---|---|---|")
    for t in (0.0, 0.2, 0.34, 0.5, 0.67):
        ab = abstention_metrics(Answerer(best[0], by_id, min_overlap=t))
        print(f"| {t:.2f} | {ab['answered_with_correct_citation']:.1%} | {ab['correctly_abstained']:.1%} |")


if __name__ == "__main__":
    main()
