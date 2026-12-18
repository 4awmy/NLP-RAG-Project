"""Tests that the synthetic corpus is valid and really contains every kind of noise."""
import json
from pathlib import Path

from documents import find_missing_metadata, load_text_documents
from make_sample_data import NOISE_PLACEHOLDERS, build_corpus, build_queries, write_sample_data


def test_corpus_has_twelve_documents_and_fifteen_queries():
    assert len(build_corpus()) == 12
    assert len(build_queries()) == 15


def test_every_query_points_to_documents_that_exist():
    titles = set(build_corpus())
    for query in build_queries():
        for relevant_title in query["relevant_titles"]:
            assert relevant_title in titles, f"{query['query_id']} -> {relevant_title}"


def test_corpus_contains_every_noise_character():
    all_text = "".join(build_corpus().values())
    for placeholder, noise_character in NOISE_PLACEHOLDERS.items():
        assert noise_character in all_text, f"{placeholder} never used"
        assert placeholder not in all_text, f"{placeholder} was not replaced"


def test_corpus_contains_layout_noise():
    all_text = "".join(build_corpus().values())
    assert "infor-\nmation" in all_text            # word broken by a hyphen at a line break
    assert "\n\n\n\n" in all_text                  # extra blank lines
    assert all_text.count("Competitive Programming Notes") == 24   # header on every page


def test_written_files_load_as_valid_documents(tmp_path: Path):
    queries_file = tmp_path / "queries.json"
    write_sample_data(tmp_path, queries_file)

    documents = load_text_documents(tmp_path)
    queries = json.loads(queries_file.read_text(encoding="utf-8"))

    assert len(documents) == 12
    assert len(queries) == 15
    for document in documents:
        assert find_missing_metadata(document) == []
        assert "\r" not in document.page_content   # written with Unix line endings


def test_every_noise_value_contains_a_non_ascii_character():
    for placeholder, noise_text in NOISE_PLACEHOLDERS.items():
        non_ascii_characters = [character for character in noise_text if ord(character) > 127]
        assert non_ascii_characters, f"{placeholder} is plain ASCII: lost in copy-paste?"