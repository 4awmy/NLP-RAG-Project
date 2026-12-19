import json
from pathlib import Path

import pytest
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter

from agentic_rag.ingestion.chunking import (
    HEADER_SEPARATOR,
    MIN_CHUNK_CHARACTERS,
    chunk_documents,
    contextual_header,
    count_tokens,
)
from agentic_rag.ingestion.metadata import ChunkMetadata
from agentic_rag.ingestion.pdf import load_pdf_documents


REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PDF = REPO_ROOT / "tests" / "data" / "sample.pdf"
SOURCES_PATH = REPO_ROOT / "data" / "sources.json"

PROBLEM_TEXT = """---
id: arrays-001
title: Pair With Target Sum
topic: arrays, hashing
difficulty: easy
---
## Statement
Given an array of n integers and a target, print the indices of two numbers that add up to it.

## Hint 1
Think about what value you would need to have seen already.

## Hint 2
A hash map from value to index lets you check that in O(1).

## Hint 3
Loop once and check whether target - a[i] is already in the map.

## Solution
```cpp
#include <bits/stdc++.h>
using namespace std;
int main() {
    return 0;
}
```

## Explanation
One pass with a hash map gives O(n) time and O(n) space.
"""

PROBLEM_METADATA = {
    "doc_id": "problem-doc",
    "source_id": "problems",
    "title": "Pair With Target Sum",
    "doc_type": "problem",
    "url": "",
    "licence": "CC BY 4.0",
    "problem_id": "arrays-001",
    "topic": "arrays, hashing",
    "difficulty": "easy",
}

BOOK_METADATA = {
    "doc_id": "book-doc",
    "source_id": "test-book",
    "title": "Test Book",
    "doc_type": "book",
    "url": "https://example.com/book.pdf",
    "licence": "CC BY 2.5",
    "chapter": "Sorting",
    "page_start": 10,
    "page_end": 20,
}

PROSE_SENTENCE = "Sorting puts the elements of a sequence into a chosen order, step by step. "
CPP_BLOCK = """```cpp
#include <vector>
#define MAX_SIZE 100
void insertion_sort(std::vector<int>& values) {
    for (int i = 1; i < (int)values.size(); i++) {
        int key = values[i];
        int j = i - 1;
        while (j >= 0 && values[j] > key) {
            values[j + 1] = values[j];
            j--;
        }
        values[j + 1] = key;
    }
}
```"""


def _make_document(text: str, **overrides) -> Document:
    """Build a book Document with BOOK_METADATA, overridden by keyword."""
    return Document(page_content=text, metadata={**BOOK_METADATA, **overrides})


def _long_book_text() -> str:
    """A chapter with several ## sections, long prose paragraphs and C++ code blocks."""
    paragraph = PROSE_SENTENCE * 6
    sections = []
    for name in ("Insertion Sort", "Merge Sort", "Quick Sort"):
        sections.append(
            f"## {name}\n\n{paragraph}\n\n{paragraph}\n\n{CPP_BLOCK}\n\n{paragraph}\n\n{paragraph}"
        )
    return "# Sorting\n\nThis chapter covers sorting algorithms in detail.\n\n" + "\n\n".join(sections)


def _assert_valid_chunks(chunks: list[Document]) -> None:
    """Check the shape every chunk must have (CONTRACT.md section 6)."""
    for chunk in chunks:
        missing = ChunkMetadata.__required_keys__ - set(chunk.metadata)
        assert not missing, f"{chunk.metadata.get('chunk_id')} misses {missing}"
        assert chunk.page_content == contextual_header(chunk.metadata) + "\n\n" + chunk.metadata["display_text"]
        assert chunk.metadata["n_tokens"] == count_tokens(chunk.metadata["display_text"])
        assert chunk.metadata["chunk_id"] == f"{chunk.metadata['doc_id']}:{chunk.metadata['chunk_index']}"
    chunk_ids = [chunk.metadata["chunk_id"] for chunk in chunks]
    assert len(chunk_ids) == len(set(chunk_ids))


def test_problem_gives_one_chunk_per_section_in_order():
    chunks = chunk_documents([Document(page_content=PROBLEM_TEXT, metadata=PROBLEM_METADATA)])

    assert len(chunks) == 6
    sections = [chunk.metadata["section"] for chunk in chunks]
    assert sections == ["statement", "hint_1", "hint_2", "hint_3", "solution", "explanation"]
    headings = [chunk.metadata["heading"] for chunk in chunks]
    assert headings == ["Statement", "Hint 1", "Hint 2", "Hint 3", "Solution", "Explanation"]
    assert [chunk.metadata["chunk_index"] for chunk in chunks] == [0, 1, 2, 3, 4, 5]
    _assert_valid_chunks(chunks)


def test_problem_front_matter_is_stripped_and_solution_code_kept_whole():
    chunks = chunk_documents([Document(page_content=PROBLEM_TEXT, metadata=PROBLEM_METADATA)])

    for chunk in chunks:
        assert "difficulty: easy" not in chunk.metadata["display_text"]
    solution = chunks[4]
    assert solution.metadata["display_text"].startswith("## Solution\n```cpp")
    assert "    return 0;" in solution.metadata["display_text"]


def test_problem_with_a_missing_section_is_rejected():
    text = PROBLEM_TEXT.replace("## Hint 3\n", "## Hint three\n")

    with pytest.raises(ValueError, match="Hint 3"):
        chunk_documents([Document(page_content=text, metadata=PROBLEM_METADATA)])


def test_source_metadata_is_copied_unchanged():
    chunks = chunk_documents([Document(page_content=PROBLEM_TEXT, metadata=PROBLEM_METADATA)])

    for chunk in chunks:
        for key, value in PROBLEM_METADATA.items():
            assert chunk.metadata[key] == value


def test_header_skips_empty_chapter_and_uses_the_separator():
    with_chapter = {"title": "Book", "chapter": "Graphs", "heading": "BFS"}
    without_chapter = {"title": "Pair With Target Sum", "chapter": "", "heading": "Hint 1"}
    missing_chapter = {"title": "Pair With Target Sum", "heading": "Hint 1"}

    assert contextual_header(with_chapter) == f"Book{HEADER_SEPARATOR}Graphs{HEADER_SEPARATOR}BFS"
    assert contextual_header(without_chapter) == f"Pair With Target Sum{HEADER_SEPARATOR}Hint 1"
    assert contextual_header(missing_chapter) == contextual_header(without_chapter)
    assert HEADER_SEPARATOR == " \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK} "


def test_header_does_not_repeat_a_part():
    metadata = {"title": "Binary Search", "heading": "Binary Search"}

    assert contextual_header(metadata) == "Binary Search"


def test_short_guideline_gives_one_chunk():
    text = "### C.1: Organize related data into structures\n\nKeep related data together in a struct or class."
    document = _make_document(text, doc_type="guideline", title="C.1: Organize related data into structures")
    del document.metadata["chapter"]

    chunks = chunk_documents([document])

    assert len(chunks) == 1
    assert chunks[0].metadata["section"] == "body"
    assert chunks[0].metadata["heading"] == "C.1: Organize related data into structures"
    assert chunks[0].metadata["display_text"] == text
    _assert_valid_chunks(chunks)


def test_long_guideline_is_split_by_size():
    text = "### R.1: Manage resources automatically\n\n" + (PROSE_SENTENCE * 40)
    document = _make_document(text, doc_type="guideline", title="R.1: Manage resources automatically")

    chunks = chunk_documents([document], chunk_size=500, chunk_overlap=50)

    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk.metadata["display_text"]) <= 500
    _assert_valid_chunks(chunks)


def test_long_book_chapter_captures_the_heading_of_each_chunk():
    chunks = chunk_documents([_make_document(_long_book_text())], chunk_size=500, chunk_overlap=50)

    headings = []
    for chunk in chunks:
        if chunk.metadata["heading"] not in headings:
            headings.append(chunk.metadata["heading"])
        assert chunk.metadata["section"] == "body"
    assert headings == ["Sorting", "Insertion Sort", "Merge Sort", "Quick Sort"]
    merge_sort_chunks = [chunk for chunk in chunks if chunk.metadata["heading"] == "Merge Sort"]
    assert len(merge_sort_chunks) > 1
    assert merge_sort_chunks[0].metadata["display_text"].startswith("## Merge Sort")
    _assert_valid_chunks(chunks)


def test_chunks_respect_chunk_size_except_code_merged_ones():
    chunk_size = 400
    chunks = chunk_documents([_make_document(_long_book_text())], chunk_size=chunk_size, chunk_overlap=50)

    for chunk in chunks:
        display_text = chunk.metadata["display_text"]
        assert len(display_text) <= chunk_size or "```" in display_text


def test_no_chunk_has_an_odd_number_of_fence_lines():
    long_code_block = "```cpp\n" + "int value = 0;\n" * 60 + "```"
    text = _long_book_text() + "\n\n## Long Code\n\n" + long_code_block + "\n\n" + PROSE_SENTENCE * 5

    chunks = chunk_documents([_make_document(text)], chunk_size=300, chunk_overlap=50)

    assert any("int value = 0;" in chunk.metadata["display_text"] for chunk in chunks)
    for chunk in chunks:
        fence_lines = 0
        for line in chunk.metadata["display_text"].split("\n"):
            if line.strip().startswith("```"):
                fence_lines += 1
        assert fence_lines % 2 == 0, chunk.metadata["chunk_id"]


def test_markdown_header_splitter_ignores_hash_lines_inside_fences():
    splitter = MarkdownHeaderTextSplitter([("#", "heading_1"), ("##", "heading_2")])
    text = "## Real Heading\n\nText.\n\n```cpp\n#include <vector>\n# define MAX 10\n```\n\nMore text."

    pieces = splitter.split_text(text)

    assert len(pieces) == 1
    assert pieces[0].metadata == {"heading_2": "Real Heading"}


def test_include_inside_a_fence_is_not_a_heading_and_code_keeps_its_indentation():
    text = "## Insertion Sort\n\n" + PROSE_SENTENCE * 2 + "\n\n" + CPP_BLOCK + "\n\nAfter the code."

    chunks = chunk_documents([_make_document(text)])

    assert len(chunks) == 1
    assert chunks[0].metadata["heading"] == "Insertion Sort"
    assert CPP_BLOCK in chunks[0].metadata["display_text"]
    assert "\n\n" in chunks[0].metadata["display_text"]


def test_tiny_chunks_are_dropped_but_an_only_chunk_is_kept():
    # The tiny piece sits between two pieces too big to merge with, so it stays tiny.
    big_section = PROSE_SENTENCE * 4
    text = f"## Big A\n\n{big_section}\n\n## Tiny\n\nToo short.\n\n## Big B\n\n{big_section}"

    chunks = chunk_documents([_make_document(text)], chunk_size=200, chunk_overlap=20)
    only_chunk = chunk_documents([_make_document("## Chapter 5")])

    headings = [chunk.metadata["heading"] for chunk in chunks]
    assert "Tiny" not in headings
    assert "Big A" in headings and "Big B" in headings
    assert [chunk.metadata["chunk_index"] for chunk in chunks] == list(range(len(chunks)))
    assert len(only_chunk) == 1
    assert len(only_chunk[0].metadata["display_text"]) < MIN_CHUNK_CHARACTERS


def test_tiny_heading_sections_are_merged_up_to_chunk_size():
    # Like a3c5, where the parser turned sentence fragments into ## headings.
    sections = []
    for number in range(12):
        sections.append(f"## Fragment {number}\n\nA short sentence about step {number}.")
    text = "\n\n".join(sections)

    chunks = chunk_documents([_make_document(text)], chunk_size=300, chunk_overlap=30)

    assert 1 < len(chunks) < 12
    assert chunks[0].metadata["heading"] == "Fragment 0"
    all_display_text = ""
    for chunk in chunks:
        assert len(chunk.metadata["display_text"]) <= 300
        all_display_text += chunk.metadata["display_text"]
    for number in range(12):
        assert f"## Fragment {number}\n" in all_display_text
    _assert_valid_chunks(chunks)


def test_a_piece_bigger_than_chunk_size_is_not_merged_with_its_neighbours():
    intro = "## Before\n\nA short intro that is still long enough to be kept."
    outro = "## After\n\nA short outro that is still long enough to be kept."
    text = intro + "\n\n## Huge\n\n" + PROSE_SENTENCE * 10 + "\n\n" + outro

    chunks = chunk_documents([_make_document(text)], chunk_size=400, chunk_overlap=40)

    huge_chunks = [chunk for chunk in chunks if chunk.metadata["heading"] == "Huge"]
    assert len(huge_chunks) > 1
    for chunk in chunks:
        if chunk.metadata["heading"] != "Huge":
            assert "Sorting puts" not in chunk.metadata["display_text"]
    assert chunks[0].metadata["heading"] == "Before"
    assert chunks[-1].metadata["heading"] == "After"


def test_pieces_with_an_open_fence_are_not_merged():
    # The parser can leave a fence unclosed at the end of a document; never glue onto it.
    text = (
        "## Intro\n\nSome words before the code, long enough to be kept as a chunk.\n\n"
        "## Code\n\n```cpp\nint broken_value = 1;\nint another_value = 2;"
    )

    chunks = chunk_documents([_make_document(text)], chunk_size=500, chunk_overlap=50)

    assert [chunk.metadata["heading"] for chunk in chunks] == ["Intro", "Code"]


def test_unknown_doc_type_is_rejected():
    with pytest.raises(ValueError, match="Unknown doc_type"):
        chunk_documents([_make_document("Some text.", doc_type="video")])


def test_real_sample_pdf_gives_valid_chunks():
    with open(SOURCES_PATH, encoding="utf-8") as sources_file:
        sources = json.load(sources_file)
    source = None
    for candidate in sources:
        if candidate["id"] == "ods":
            source = {**candidate, "skip_pages": []}
    assert source is not None

    documents = load_pdf_documents(SAMPLE_PDF, source)
    chunks = chunk_documents(documents)

    assert len(chunks) >= len(documents)
    _assert_valid_chunks(chunks)
    for chunk in chunks:
        assert chunk.metadata["section"] == "body"
        assert chunk.metadata["source_id"] == "ods"
        assert chunk.metadata["display_text"].count("```") % 2 == 0
