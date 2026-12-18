import pytest

from agentic_rag.ingestion import build_index


def test_index_build_is_a_placeholder_until_stage_2_2():
    with pytest.raises(NotImplementedError):
        build_index.build_index()
