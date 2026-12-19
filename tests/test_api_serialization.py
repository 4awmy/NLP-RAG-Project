from langchain_core.documents import Document

from agentic_rag.api.serialization import to_json_safe


def test_document_serializes_with_metadata_and_truncated_snippet():
    document = Document(
        page_content="fallback",
        metadata={
            "chunk_id": "chunk-1",
            "title": "Title",
            "heading": "Heading",
            "source_id": "source-1",
            "doc_type": "book",
            "section": "body",
            "display_text": "x" * 350,
            "private": "not exposed",
        },
    )

    result = to_json_safe({"documents": [document]})

    assert result == {
        "documents": [
            {
                "chunk_id": "chunk-1",
                "title": "Title",
                "heading": "Heading",
                "source_id": "source-1",
                "doc_type": "book",
                "section": "body",
                "snippet": "x" * 300,
            }
        ]
    }


def test_non_json_values_are_dropped_recursively():
    result = to_json_safe({"keep": [1, object(), {"drop": object(), "text": "safe"}]})

    assert result == {"keep": [1, {"text": "safe"}]}
