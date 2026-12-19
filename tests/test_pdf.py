from pathlib import Path

from agentic_rag.ingestion.pdf import _Line, _render_page, load_pdf_documents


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


def _line(text, top, monospace=False):
    characters = [
        {
            "text": character,
            "x0": 10 + index * 6,
            "x1": 16 + index * 6,
            "top": top,
            "bottom": top + 10,
            "size": 10,
            "fontname": "Courier" if monospace else "Times",
        }
        for index, character in enumerate(text)
    ]
    return _Line(
        page_number=1,
        page_height=1000,
        top=top,
        bottom=top + 10,
        text=text,
        font_size=10,
        monospace_ratio=1 if monospace else 0,
        bold_ratio=0,
        characters=characters,
    )


def test_pdf_parser_keeps_short_monospace_fragments_inside_prose():
    for fragment in ("w", "w2"):
        lines = [
            _line("The value is 2^", 20),
            _line(fragment, 35, monospace=True),
            _line("− 1.", 50),
        ]

        rendered = _render_page(lines, set(), body_size=10, largest_heading_size=10)

        assert len(rendered) == 1
        assert "```cpp" not in rendered[0]
        assert fragment in rendered[0]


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
