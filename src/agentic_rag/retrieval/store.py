"""FAISS vector-store and filtered retriever helpers."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from langchain_community.vectorstores import FAISS
from langchain_core.retrievers import BaseRetriever

from agentic_rag import llm
from agentic_rag.config import settings
from agentic_rag.errors import IndexModelMismatchError, IndexNotFoundError
from agentic_rag.graph.state import DocType, Section


@lru_cache
def get_vectorstore() -> FAISS:
    index_dir = Path(settings.index_dir)
    index_files = (index_dir / "index.faiss", index_dir / "index.pkl")
    if not all(path.is_file() for path in index_files):
        raise IndexNotFoundError()

    meta_path = index_dir / "index_meta.json"
    if meta_path.is_file():
        with meta_path.open("r", encoding="utf-8") as meta_file:
            metadata = json.load(meta_file)
        indexed_model = metadata.get("embedding_model") or metadata.get("model")
        if indexed_model and indexed_model != settings.embed_model:
            raise IndexModelMismatchError(indexed_model)

    # index.pkl is a pickle; loading our own project-built index is required for FAISS.
    # Do not enable this for indexes downloaded from untrusted sources.
    return FAISS.load_local(
        str(index_dir),
        llm.get_embeddings(),
        allow_dangerous_deserialization=True,
    )


def get_retriever(
    k: int | None = None,
    exclude_sections: list[Section] | None = None,
    doc_types: list[DocType] | None = None,
    search_type: Literal["similarity", "mmr"] | None = None,
) -> BaseRetriever:
    k = k or settings.top_k
    search_type = search_type or settings.search_type
    if search_type not in {"similarity", "mmr"}:
        raise ValueError("search_type must be 'similarity' or 'mmr'")

    excluded = set(exclude_sections or [])
    allowed_types = set(doc_types or [])

    def metadata_filter(metadata: dict) -> bool:
        if metadata.get("section") in excluded:
            return False
        if allowed_types and metadata.get("doc_type") not in allowed_types:
            return False
        return True

    search_kwargs = {
        "k": k,
        "fetch_k": settings.fetch_k,
        "filter": metadata_filter,
    }
    if search_type == "mmr":
        search_kwargs["lambda_mult"] = 0.5
    return get_vectorstore().as_retriever(
        search_type=search_type,
        search_kwargs=search_kwargs,
    )
