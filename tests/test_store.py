import pytest

from agentic_rag.errors import IndexNotFoundError
from agentic_rag.retrieval import store


def test_missing_index_raises_contract_error(monkeypatch, tmp_path):
    original_index_dir = store.settings.index_dir
    object.__setattr__(store.settings, "index_dir", str(tmp_path))
    store.get_vectorstore.cache_clear()
    try:
        with pytest.raises(IndexNotFoundError):
            store.get_vectorstore()
    finally:
        object.__setattr__(store.settings, "index_dir", original_index_dir)
        store.get_vectorstore.cache_clear()


def test_retriever_rejects_unknown_search_type(monkeypatch):
    monkeypatch.setattr(store, "get_vectorstore", lambda: object())
    with pytest.raises(ValueError, match="similarity.*mmr"):
        store.get_retriever(search_type="unknown")
