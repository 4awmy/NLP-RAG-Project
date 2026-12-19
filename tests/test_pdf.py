from pathlib import Path

from agentic_rag.ingestion.pdf import (
    _Line,
    _body_font_size,
    _chapter_documents,
    _characters_text,
    _render_page,
    _running_headers,
    load_pdf_documents,
)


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


def _line(text, top, monospace=False, font_size=10, page_number=1):
    characters = [
        {
            "text": character,
            "x0": 10 + index * 6,
            "x1": 16 + index * 6,
            "top": top,
            "bottom": top + 10,
            "size": font_size,
            "fontname": "Courier" if monospace else "Times",
        }
        for index, character in enumerate(text)
    ]
    return _Line(
        page_number=page_number,
        page_height=1000,
        top=top,
        bottom=top + 10,
        text=text,
        font_size=font_size,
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


def test_pdf_parser_estimates_body_font_without_code_glyphs():
    lines = [
        _line("A prose line.", 20, font_size=10),
        _line("int value;", 35, monospace=True, font_size=8),
        _line("Another prose line.", 50, font_size=10),
    ]

    body_size = _body_font_size([lines])

    assert body_size == 10
    assert _render_page(
        [lines[0]], set(), body_size=body_size, largest_heading_size=14
    ) == ["A prose line."]


def test_pdf_parser_ignores_chapter_specific_running_headers():
    lines_by_page = [
        [_line("Chapter 1. Algorithms", 20, page_number=1)],
        [_line("Chapter 1. Algorithms", 20, page_number=2)],
        [_line("Chapter 2. Data Structures", 20, page_number=3)],
        [_line("Chapter 2. Data Structures", 20, page_number=4)],
    ]

    headers = _running_headers(lines_by_page)

    assert headers == {"chapter 1. algorithms", "chapter 2. data structures"}
    assert _render_page(
        lines_by_page[0], headers, body_size=10, largest_heading_size=10
    ) == []
    code_lines = [
        _line("int value;", 20, monospace=True, page_number=1),
        lines_by_page[0][0],
        _line("return value;", 50, monospace=True, page_number=1),
    ]
    assert _render_page(
        code_lines, headers, body_size=10, largest_heading_size=10
    ) == ["```cpp\nint value;\nreturn value;\n```"]


def test_pdf_parser_keeps_figure_labels_out_of_cpp_fences():
    lines = [
        _line("Values:", 20, monospace=True),
        _line("7 6 0", 35, monospace=True),
        _line("5 4 0", 50, monospace=True),
        _line("0 1 9", 65, monospace=True),
    ]

    rendered = _render_page(lines, set(), body_size=10, largest_heading_size=10)

    assert len(rendered) == 1
    assert "```cpp" not in rendered[0]
    assert "Values:" in rendered[0]
    assert "7 6 0" in rendered[0]


def test_pdf_parser_maps_math_extension_glyphs_and_drops_unknown_glyphs():
    characters = [
        {"text": "(cid:0)", "x0": 0, "x1": 5, "size": 10, "fontname": "LMMathExtension"},
        {"text": "n", "x0": 5, "x1": 10, "size": 10, "fontname": "LMMathItalic"},
        {"text": "(cid:1)", "x0": 10, "x1": 15, "size": 10, "fontname": "LMMathExtension"},
        {"text": "(cid:2)", "x0": 15, "x1": 20, "size": 10, "fontname": "LMMathExtension"},
    ]

    assert _characters_text(characters) == "(n)"


def test_pdf_parser_merges_adjacent_code_blocks_across_pages():
    pages = [
        (1, ["# Hash Tables", "```cpp\n}\n```"]),
        (2, ["```cpp\n  if (key) {\n    return value;\n  }\n```"]),
    ]

    chapters = _chapter_documents(pages)

    assert len(chapters) == 1
    assert chapters[0][1] == (
        "# Hash Tables\n\n"
        "```cpp\n}\n  if (key) {\n    return value;\n  }\n```"
    )


def test_pdf_parser_does_not_merge_code_blocks_across_prose():
    pages = [
        (
            1,
            [
                "# Hash Tables",
                "```cpp\nint value;\n```",
                "Description of the following example.",
                "```cpp\nreturn value;\n```",
            ],
        ),
    ]

    chapters = _chapter_documents(pages)

    assert chapters[0][1].count("```cpp") == 2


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
