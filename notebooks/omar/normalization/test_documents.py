"""Tests for the lab's document loader and adapter."""
from pathlib import Path

from langchain_core.documents import Document

from documents import (
    find_missing_metadata,
    load_text_documents,
    make_doc_id,
    pages_to_documents,
    read_raw_text,
)


def test_make_doc_id_is_stable_and_16_characters():
    first_id = make_doc_id("sample", "d01.txt")
    second_id = make_doc_id("sample", "d01.txt")
    assert first_id == second_id
    assert len(first_id) == 16


def test_read_raw_text_keeps_windows_line_endings(tmp_path: Path):
    text_file = tmp_path / "crlf.txt"
    text_file.write_bytes(b"line one\r\nline two")
    assert read_raw_text(text_file) == "line one\r\nline two"


def test_load_text_documents_keeps_text_untouched(tmp_path: Path):
    (tmp_path / "b_second.txt").write_text("Merge sort is stable.", encoding="utf-8")
    (tmp_path / "a_first.txt").write_text("We ﬁrst sort the array.", encoding="utf-8")
    (tmp_path / "notes.md").write_text("not a .txt file", encoding="utf-8")

    documents = load_text_documents(tmp_path)

    titles = [document.metadata["title"] for document in documents]
    assert titles == ["a_first", "b_second"]
    assert documents[0].page_content == "We ﬁrst sort the array."
    assert find_missing_metadata(documents[0]) == []


def test_pages_to_documents_numbers_pages_from_one():
    documents = pages_to_documents(["page one text", "page two text"], "cph", "Handbook")
    page_numbers = [document.metadata["page_start"] for document in documents]
    assert page_numbers == [1, 2]
    assert find_missing_metadata(documents[1]) == []


def test_find_missing_metadata_reports_missing_keys():
    document = Document(page_content="text", metadata={"doc_id": "x", "title": "t"})
    assert find_missing_metadata(document) == ["doc_type", "licence", "source_id", "url"]