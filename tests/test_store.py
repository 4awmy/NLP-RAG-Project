import pytest

from agentic_rag.retrieval import store


def test_retriever_is_a_placeholder_until_stage_2_3():
    with pytest.raises(NotImplementedError):
        store.get_retriever()
