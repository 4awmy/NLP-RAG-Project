"""Retrieve knowledge-base documents for the current tutoring turn."""

import re

from langchain_core.documents import Document

from agentic_rag.config import settings
from agentic_rag.graph.state import GraphState
from agentic_rag.retrieval import store


def _error_lines(question: str) -> list[str]:
    patterns = re.compile(
        r"(error|exception|traceback|failed|segmentation fault|warning|\.cpp:\d+)",
        re.IGNORECASE,
    )
    return [line.strip() for line in question.splitlines() if patterns.search(line)]


def build_retrieval_query(state: GraphState) -> str:
    if state.get("search_query"):
        query = state["search_query"]
    else:
        problem = state.get("current_problem", "")
        question = state["question"]
        query = f"{problem} {question}".strip() if problem and problem != question else question

    if state.get("help_mode") == "debug":
        error_text = "\n".join(_error_lines(state["question"]))
        code = state.get("student_code", "")[:400]
        suffix_parts = [part for part in (error_text, code) if part]
        if suffix_parts:
            suffix = "\n".join(suffix_parts)
            query = f"{query}\n{suffix}"
    return query


def _filters(help_mode: str | None) -> tuple[list[str] | None, list[str] | None]:
    if help_mode == "hint":
        return ["solution"], None
    if help_mode == "explain":
        return None, ["book", "explanation", "guideline"]
    if help_mode == "debug":
        return None, ["guideline", "book", "explanation"]
    return None, None


def _document_key(document: Document) -> str:
    metadata = document.metadata or {}
    chunk_id = metadata.get("chunk_id")
    if chunk_id:
        return f"chunk:{chunk_id}"
    doc_id = metadata.get("doc_id")
    if doc_id:
        return f"doc:{doc_id}:{document.page_content}"
    source = metadata.get("source", "")
    return f"{source}:{document.page_content}"


def _deduplicate(documents: list[Document]) -> list[Document]:
    unique: list[Document] = []
    seen: set[str] = set()
    for document in documents:
        key = _document_key(document)
        if key not in seen:
            seen.add(key)
            unique.append(document)
    return unique


def _filter_label(help_mode: str | None) -> str:
    if help_mode == "hint":
        return "hint filter"
    if help_mode == "explain":
        return "explain filter"
    if help_mode == "debug":
        return "debug filter"
    return "full solution filter"


def retrieve_node(state: GraphState) -> dict:
    query = build_retrieval_query(state)
    help_mode = state.get("help_mode")
    exclude_sections, doc_types = _filters(help_mode)
    k = settings.top_k * 2 if state.get("complexity") == "complex" else settings.top_k

    retriever = store.get_retriever(
        k=k,
        exclude_sections=exclude_sections,
        doc_types=doc_types,
    )
    documents = retriever.invoke(query)

    if not documents and doc_types:
        retriever = store.get_retriever(
            k=k,
            exclude_sections=exclude_sections,
            doc_types=None,
        )
        documents = retriever.invoke(query)

    documents = _deduplicate(documents)
    filter_label = _filter_label(help_mode)
    short_query = query.replace("\n", " ")[:60]
    return {
        "documents": documents,
        "trace": [f'retrieve: {len(documents)} docs for "{short_query}" ({filter_label})'],
    }
