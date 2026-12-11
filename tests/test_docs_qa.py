import pytest
from fastapi.testclient import TestClient

from docs_qa import service
from docs_qa.answer import ABSTAIN, Answerer
from docs_qa.retrievers import BM25, CharNgram, Hybrid
from docs_qa.service import Doc, KnowledgeBase
from docs_qa.text import chunk_document, tokens

DOCS = [
    (
        "refunds",
        "Refund policy",
        "Customers can request a full refund within 30 days of purchase. "
        "After 30 days we offer prorated account credit instead of cash.",
    ),
    (
        "sso",
        "Single sign-on",
        "SAML single sign-on is available on the Business and Enterprise plans. "
        "Supported identity providers are Okta, Azure AD and Google Workspace.",
    ),
    (
        "rate-limits",
        "API rate limits",
        "The public API allows 600 requests per minute per API key. "
        "Exceeding the limit returns HTTP 429 with a Retry-After header.",
    ),
]


def build(retriever):
    chunks = [c for d in DOCS for c in chunk_document(*d)]
    retriever.index(chunks)
    return retriever, {c.id: c for c in chunks}


class FakeLLM:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def chat(self, system: str, user: str) -> str:
        self.prompts.append(user)
        return self.reply


def test_tokens_drop_stopwords_and_stem():
    assert tokens("What are the Refunds?") == ["refund"]


def test_chunking_overlaps_and_prefixes_title():
    body = " ".join(f"Sentence number {i} has some words in it." for i in range(40))
    chunks = chunk_document("d", "Title", body, max_words=50, overlap=1)
    assert len(chunks) > 1
    assert all(c.text.startswith("Title. ") for c in chunks)
    last_sentence_of_first = chunks[0].text.split(". ")[-1]
    assert last_sentence_of_first.rstrip(".") in chunks[1].text


@pytest.mark.parametrize("cls", [BM25, CharNgram])
def test_exact_question_ranks_gold_first(cls):
    r, by_id = build(cls())
    top = r.search("Which identity providers support single sign-on?", 3)
    assert by_id[top[0][0]].doc_id == "sso"


def test_char_ngram_handles_typos():
    r, by_id = build(CharNgram())
    assert by_id[r.search("refnd polcy", 1)[0][0]].doc_id == "refunds"


def test_hybrid_fuses_rankings():
    r, by_id = build(Hybrid([BM25(), CharNgram()]))
    assert by_id[r.search("HTTP 429 too many requests", 1)[0][0]].doc_id == "rate-limits"


def test_abstains_before_calling_model_when_nothing_matches():
    r, by_id = build(BM25())
    llm = FakeLLM("should not be called [1]")
    a = Answerer(r, by_id, llm=llm).ask("Who is the chief executive?")
    assert a.abstained and a.text == ABSTAIN and llm.prompts == []


def test_valid_citation_is_kept():
    r, by_id = build(BM25())
    a = Answerer(r, by_id, llm=FakeLLM("You have 30 days [1].")).ask("How long do I have to get a refund?")
    assert not a.abstained and a.citations == ["refunds#0"]


def test_answer_without_valid_citation_becomes_abstention():
    r, by_id = build(BM25())
    a = Answerer(r, by_id, llm=FakeLLM("You have 30 days [9].")).ask("How long do I have to get a refund?")
    assert a.abstained


def test_model_refusal_is_respected():
    r, by_id = build(BM25())
    a = Answerer(r, by_id, llm=FakeLLM(ABSTAIN)).ask("How long do I have to get a refund?")
    assert a.abstained


@pytest.fixture
def client():
    service.set_kb(KnowledgeBase(llm=None))
    yield TestClient(service.app)
    service.set_kb(None)


def test_api_flow(client):
    assert client.post("/ask", json={"question": "refund window?"}).status_code == 409
    r = client.post("/documents", json=[{"id": i, "title": t, "body": b} for i, t, b in DOCS])
    assert r.json() == {"docs": 3, "chunks": 3}
    body = client.post("/ask", json={"question": "How many days to request a full refund?"}).json()
    assert body["citations"] == ["refunds#0"] and "30 days" in body["answer"]


def test_reingest_replaces_document(client):
    client.post("/documents", json=[Doc(id="x", title="T", body="Old text here.").model_dump()])
    client.post("/documents", json=[Doc(id="x", title="T", body="New text here.").model_dump()])
    assert client.get("/health").json()["docs"] == 1
