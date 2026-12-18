"""Shared pytest fixtures. See tests/README.md for how to use them."""
import pytest
from fakes import FakeLLM, FakeRetriever
from langchain_core.embeddings import DeterministicFakeEmbedding

from agentic_rag import llm
from agentic_rag.retrieval import store

FAKE_EMBEDDING_SIZE = 64


@pytest.fixture
def fake_llm(monkeypatch) -> FakeLLM:
    """Every `llm.get_llm(role)` call returns this one FakeLLM."""
    fake = FakeLLM()
    monkeypatch.setattr(llm, "get_llm", lambda role: fake)
    return fake


@pytest.fixture
def fake_retriever(monkeypatch) -> FakeRetriever:
    """`store.get_retriever(...)` returns this FakeRetriever."""
    fake = FakeRetriever()
    monkeypatch.setattr(store, "get_retriever", fake.search)
    return fake


@pytest.fixture
def fake_embeddings(monkeypatch) -> DeterministicFakeEmbedding:
    """`llm.get_embeddings()` returns deterministic vectors: same text, same vector."""
    fake = DeterministicFakeEmbedding(size=FAKE_EMBEDDING_SIZE)
    monkeypatch.setattr(llm, "get_embeddings", lambda: fake)
    return fake
