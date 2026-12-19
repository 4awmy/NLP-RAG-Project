import pytest
from langchain_core.documents import Document

from agentic_rag.graph.nodes.grade_docs import grade_docs_node
from agentic_rag.graph.schemas import DocGrade


def _documents():
    return [
        Document(
            page_content="Binary search halves the remaining search interval.",
            metadata={"chunk_id": "binary-search"},
        ),
        Document(
            page_content="A hash table maps keys to values.",
            metadata={"chunk_id": "hash-table"},
        ),
    ]


@pytest.mark.parametrize(
    ("grades", "expected_ids", "expected_score", "expected_reason"),
    [
        (
            [(True, 0.9, "Directly relevant."), (True, 0.8, "Useful context.")],
            ["binary-search", "hash-table"],
            1.0,
            "",
        ),
        (
            [(False, 0.1, "Unrelated topic."), (False, 0.2, "Different concept.")],
            [],
            0.0,
            "Unrelated topic.; Different concept.",
        ),
        (
            [(True, 0.7, "Relevant algorithm."), (False, 0.2, "Different concept.")],
            ["binary-search"],
            0.5,
            "Different concept.",
        ),
    ],
)
def test_grade_docs_batches_all_documents_and_filters_results(
    fake_llm,
    monkeypatch,
    grades,
    expected_ids,
    expected_score,
    expected_reason,
):
    documents = _documents()
    fake_llm.set(
        [DocGrade(relevant=relevant, score=score, reason=reason) for relevant, score, reason in grades]
    )
    batch_calls = []
    original_batch = fake_llm.batch

    def track_batch(inputs, config=None, **kwargs):
        batch_calls.append((inputs, config))
        return original_batch(inputs, config=config, **kwargs)

    monkeypatch.setattr(fake_llm, "batch", track_batch)

    result = grade_docs_node(
        {
            "question": "How does binary search work?",
            "help_mode": "explain",
            "documents": documents,
            "retry_count": 0,
        }
    )

    assert len(batch_calls) == 1
    inputs, config = batch_calls[0]
    assert len(inputs) == len(documents)
    assert config == {"max_concurrency": 8}
    assert all("How does binary search work?" in prompt for prompt in inputs)
    assert all("explain" in prompt for prompt in inputs)
    assert all(document.page_content in prompt for document, prompt in zip(documents, inputs))
    assert [document.metadata["chunk_id"] for document in result["documents"]] == expected_ids
    assert result["doc_grade"] == {
        "passed": bool(expected_ids),
        "score": expected_score,
        "relevant": len(expected_ids),
        "total": len(documents),
        "reason": expected_reason,
    }
    assert result["low_confidence"] is False
    assert result["trace"] == ["grade_docs: {}/2 relevant".format(len(expected_ids))]


def test_grade_docs_handles_empty_documents_without_calling_model(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("The grader must not be called without documents.")

    monkeypatch.setattr("agentic_rag.graph.nodes.grade_docs.llm.get_llm", fail_if_called)

    result = grade_docs_node({"documents": [], "retry_count": 0})

    assert result["documents"] == []
    assert result["doc_grade"] == {
        "passed": False,
        "score": 0.0,
        "relevant": 0,
        "total": 0,
        "reason": "No documents were retrieved.",
    }
    assert result["low_confidence"] is False
    assert result["trace"] == ["grade_docs: 0/0 relevant"]


@pytest.mark.parametrize(
    ("retry_count", "relevant", "expected_low_confidence"),
    [(1, False, False), (2, False, True), (2, True, False)],
)
def test_grade_docs_sets_low_confidence_only_for_exhausted_failed_grades(
    fake_llm,
    retry_count,
    relevant,
    expected_low_confidence,
):
    fake_llm.set([DocGrade(relevant=relevant, score=0.5, reason="Grade result.")])

    result = grade_docs_node(
        {
            "question": "How does binary search work?",
            "help_mode": "explain",
            "documents": _documents()[:1],
            "retry_count": retry_count,
        }
    )

    assert result["low_confidence"] is expected_low_confidence
