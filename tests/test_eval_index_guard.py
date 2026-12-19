from pathlib import Path

import pytest
from langchain_core.documents import Document

from agentic_rag.ingestion.build_index import build_index


def test_build_index_rejects_documents_under_eval(tmp_path, monkeypatch):
    eval_file = tmp_path / "data" / "eval" / "heldout.md"
    eval_file.parent.mkdir(parents=True)
    eval_file.write_text("held-out", encoding="utf-8")

    document = Document(
        "held-out",
        metadata={"source": str(eval_file)},
    )
    with pytest.raises(ValueError, match="data/eval"):
        build_index(documents=[document], embeddings=object(), index_dir=tmp_path / "index")
