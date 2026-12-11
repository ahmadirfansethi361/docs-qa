# docs-qa

![CI](https://github.com/ahmadirfansethi361/docs-qa/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Grounded question answering over your own documents, built to be **measured**, not just demoed: hybrid retrieval, answers with verified citations, refusal when the documents do not contain the answer, and an eval harness that shows exactly where each retriever wins and fails.

## Why this exists

Most RAG demos answer the happy-path question and stop. In production, users misspell things, ask in different words from the docs, and ask questions the docs do not cover. A support bot that confidently invents a refund policy is worse than no bot. This project treats those three cases as first-class and puts a number on each.

## How it works

```mermaid
flowchart LR
    Q[Question] --> R1[BM25<br/>exact terms, IDs, codes]
    Q --> R2[Char n-gram TF-IDF<br/>typos, word forms]
    Q --> R3[Embeddings<br/>paraphrase, optional]
    R1 & R2 & R3 --> F[Reciprocal Rank Fusion]
    F --> G{Question terms<br/>covered by top chunks?}
    G -- no --> A1[Abstain<br/>no model call]
    G -- yes --> L[LLM answers from<br/>numbered sources only]
    L --> V{Citations point at<br/>retrieved chunks?}
    V -- no --> A1
    V -- yes --> OK[Answer + citations + sources]
```

| Piece | Decision |
|---|---|
| **Chunking** | Sentence-packed chunks with one-sentence overlap, title prefixed to every chunk so a chunk read alone still says what it is about. |
| **BM25** | Implemented from scratch with an inverted index. Wins on exact terms like `HTTP 429`. |
| **Char n-gram TF-IDF** | 3 to 5 character grams. Matches `rotatd` to `rotated` without a spell checker. |
| **Dense retrieval** | Any OpenAI-compatible embeddings endpoint, cosine similarity in NumPy. Optional, so the project runs without an API key. |
| **Fusion** | Reciprocal Rank Fusion uses ranks, not scores, so BM25 (0 to 30) and cosine (0 to 1) combine without per-corpus weight tuning. |
| **Abstention** | Two gates enforced in code: a cheap term-coverage check before the model is called, and a citation check after. An answer with no valid citation is turned into a refusal. |

## Quick start

```bash
git clone https://github.com/ahmadirfansethi361/docs-qa.git
cd docs-qa
pip install -e ".[dev]"
make run        # http://localhost:8000/docs
```

```bash
curl -X POST localhost:8000/documents -H "Content-Type: application/json" \
  -d '[{"id": "rate-limits", "title": "API rate limits", "body": "The public API allows 600 requests per minute per API key on paid plans. Exceeding the limit returns HTTP 429 with a Retry-After header."}]'

curl -X POST localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "why am i getting 429 erors"}'
```

Real output (offline mode, no API key):

```json
{
  "answer": "Exceeding the limit returns HTTP 429 with a Retry-After header. [1]",
  "citations": ["rate-limits#0"],
  "abstained": false,
  "sources": [{ "n": 1, "id": "rate-limits#0", "title": "API rate limits", "text": "..." }]
}
```

Set `LLM_API_KEY` (or point `LLM_BASE_URL` at Ollama) to switch on embeddings and generated answers.

## Evaluation

The eval set is a 24-document internal handbook for a fictional SaaS company with **72 answerable questions** in three styles (exact wording, paraphrase, typo / informal) and **8 unanswerable questions**. Everything below is produced by `make eval` and runs in CI on every push.

### Retrieval (offline, no API key)

| Retriever | Hit@1 | MRR | Recall@5 | Hit@1 exact | Hit@1 paraphrase | Hit@1 typo |
|---|---|---|---|---|---|---|
| BM25 | 73.6% | 0.774 | 83.3% | 100.0% | 45.8% | 75.0% |
| Char n-gram | 79.2% | 0.823 | 87.5% | 100.0% | 50.0% | 87.5% |
| Hybrid (BM25 + char n-gram) | 75.0% | 0.797 | 86.1% | 100.0% | 45.8% | 79.2% |

What this shows:

- Every lexical method is perfect when the user copies the docs' wording, and **barely better than a coin flip on paraphrases**. Keyword search cannot know that "yearly subscription" means "annual plan".
- Character n-grams beat BM25 on typos by 12.5 points, which is exactly what they are for.
- Fusing two lexical retrievers did **not** help here, because they fail on the same questions. Fusion pays off when the retrievers fail differently, which is the case for adding embeddings. Run `make eval-dense` with a key to measure it on your model.

### Abstention trade-off (extractive answerer, no LLM)

| Min term coverage | Answerable: answered with correct citation | Unanswerable: correctly refused |
|---|---|---|
| 0.00 | 79.2% | 0.0% |
| 0.20 (default) | 77.8% | 37.5% |
| 0.34 | 58.3% | 62.5% |
| 0.50 | 54.2% | 62.5% |
| 0.67 | 36.1% | 100.0% |

A threshold alone cannot both answer everything answerable and refuse everything else. The default (0.20) is set to filter obvious misses before paying for a model call and leave the finer judgement to the LLM, whose answer must then pass the citation check. That is the design: cheap gate first, expensive judgement second, verification last.

## Project layout

```
src/docs_qa/
  text.py         tokenising, light stemming, sentence chunking with overlap
  retrievers.py   BM25, char n-gram TF-IDF, dense, Reciprocal Rank Fusion
  answer.py       grounded answering, citation verification, abstention
  llm.py          OpenAI-compatible chat + embeddings client with retries
  service.py      knowledge base + FastAPI app
evals/
  kb.py           24-doc handbook, 80 labelled questions
  run_eval.py     Hit@1, MRR, Recall@k by question style + abstention sweep
tests/            retrievers, chunking, citation rules, API (fake model, no network)
```

## Roadmap

- Persist chunks and vectors in Postgres with pgvector
- Cross-encoder reranking over the fused top 20
- LLM-judged answer faithfulness in the eval, alongside citation accuracy
- Incremental indexing instead of a full rebuild on ingest

## License

MIT
