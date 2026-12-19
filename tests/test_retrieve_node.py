from langchain_core.documents import Document

from agentic_rag.config import settings
from agentic_rag.graph.nodes.retrieve import build_retrieval_query, retrieve_node


class RecordingRetriever:
    def __init__(self, documents):
        self.documents = documents
        self.calls = []

    def invoke(self, query):
        self.calls.append(query)
        return self.documents


def test_build_retrieval_query_uses_rewrite_then_problem(monkeypatch):
    assert build_retrieval_query(
        {
            "question": "How is it used?",
            "current_problem": "linked lists",
            "search_query": "linked list cycle",
        }
    ) == "linked list cycle"

    assert build_retrieval_query(
        {
            "question": "How is it used?",
            "current_problem": "linked lists",
        }
    ) == "linked lists How is it used?"


def test_build_debug_retrieval_query_appends_error_and_code(monkeypatch):
    query = build_retrieval_query(
        {
            "question": "It crashes\nerror: segfault at main.cpp:12",
            "help_mode": "debug",
            "student_code": "int main() {",
        }
    )
    assert "error: segfault at main.cpp:12" in query
    assert "int main() {" in query


def test_retrieve_node_filters_deduplicates_and_uses_complex_k(monkeypatch):
    from agentic_rag.retrieval import store

    factory_calls = []
    documents = [
        Document("first", metadata={"chunk_id": "one"}),
        Document("duplicate", metadata={"chunk_id": "one"}),
        Document("second", metadata={"chunk_id": "two"}),
    ]
    retriever = RecordingRetriever(documents)

    def fake_get_retriever(**kwargs):
        factory_calls.append(kwargs)
        return retriever

    monkeypatch.setattr(store, "get_retriever", fake_get_retriever)
    update = retrieve_node(
        {
            "question": "Explain stacks",
            "help_mode": "hint",
            "complexity": "complex",
        }
    )

    assert factory_calls == [
        {
            "k": settings.top_k * 2,
            "exclude_sections": ["solution"],
            "doc_types": None,
        }
    ]
    assert [document.metadata["chunk_id"] for document in update["documents"]] == ["one", "two"]
    assert "hint filter" in update["trace"][0]


def test_retrieve_node_falls_back_without_doc_types(monkeypatch):
    from agentic_rag.retrieval import store

    factory_calls = []
    fallback_documents = [Document("fallback", metadata={"chunk_id": "fallback"})]

    def fake_get_retriever(**kwargs):
        factory_calls.append(kwargs)
        if kwargs["doc_types"] is None:
            return RecordingRetriever(fallback_documents)
        return RecordingRetriever([])

    monkeypatch.setattr(store, "get_retriever", fake_get_retriever)
    update = retrieve_node(
        {
            "question": "Explain queues",
            "help_mode": "explain",
        }
    )

    assert len(factory_calls) == 2
    assert factory_calls[0]["doc_types"] == ["book", "explanation", "guideline"]
    assert factory_calls[1]["doc_types"] is None
    assert update["documents"] == fallback_documents
