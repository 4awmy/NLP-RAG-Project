"""Vector-store and retriever helpers.

The FAISS-backed retriever is built in stage 2.3. Until then this module only
fixes the public signature from CONTRACT.md §7, so nodes and the test fakes can
import and patch it.
"""
from typing import Literal

from langchain_core.retrievers import BaseRetriever

from agentic_rag.graph.state import DocType, Section


def get_retriever(
    k: int | None = None,
    exclude_sections: list[Section] | None = None,
    doc_types: list[DocType] | None = None,
    search_type: Literal["similarity", "mmr"] | None = None,
) -> BaseRetriever:
    raise NotImplementedError("The FAISS retriever is built in stage 2.3.")
