from pathlib import Path

from agentic_rag.ingestion.pdf import load_pdf_documents


SOURCE = {
    "id": "ods-sample",
    "title": "Open Data Structures (C++ edition)",
    "url": "https://opendatastructures.org/ods-cpp.pdf",
    "licence": "CC BY 2.5",
    "type": "pdf",
    "doc_type": "book",
    "skip_pages": [],
}
SAMPLE_PDF = Path(__file__).parent / "data" / "sample.pdf"


def test_pdf_parser_extracts_chapters_code_and_page_metadata():
    documents = load_pdf_documents(SAMPLE_PDF, SOURCE)

    assert len(documents) == 2
    chapter = next(document for document in documents if document.metadata["chapter"] == "Hash Tables")
    assert chapter.page_content.startswith("# Hash Tables")
    assert "```cpp" in chapter.page_content
    assert any(line.startswith("    ") for line in chapter.page_content.splitlines())
    assert chapter.metadata["page_start"] <= chapter.metadata["page_end"]
    assert chapter.metadata["source_id"] == SOURCE["id"]
    assert chapter.metadata["doc_id"]


def test_pdf_parser_honors_skip_pages():
    source = {**SOURCE, "skip_pages": [1]}

    documents = load_pdf_documents(SAMPLE_PDF, source)

    assert documents
    assert all(document.metadata["page_start"] == 2 for document in documents)
