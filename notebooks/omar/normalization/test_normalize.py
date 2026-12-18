"""One before/after test per normalization step, plus the named levels."""
import pytest

from normalize import (
    collapse_whitespace,
    find_repeated_line_templates,
    fix_hyphenated_line_breaks,
    join_broken_lines,
    lemmatize_words,
    lowercase,
    normalize_corpus,
    normalize_text,
    normalize_unicode,
    remove_punctuation,
    remove_repeated_lines,
    remove_stopwords,
    replace_special_characters,
    stem_words,
)


def test_nfc_merges_the_two_ways_of_writing_a_letter():
    assert normalize_unicode("nai\u0308ve", "NFC") == "na\u00efve"


def test_nfkc_also_flattens_look_alikes_and_superscripts():
    assert normalize_unicode("\uff26\uff29\uff26\uff2f", "NFKC") == "FIFO"
    assert normalize_unicode("O(n\u00b2)", "NFKC") == "O(n2)"     # meaning lost!


def test_replace_special_characters():
    before = "We \ufb01nd it\u00a0fast: algo\u00adrithm, x \u2212= 1, cout << \u201chi\u201d;"
    after = 'We find it fast: algorithm, x -= 1, cout << "hi";'
    assert replace_special_characters(before) == after


def test_fix_hyphenated_line_breaks_keeps_real_hyphens():
    assert fix_hyphenated_line_breaks("store infor-\nmation") == "store information"
    assert fix_hyphenated_line_breaks("divide-and-conquer") == "divide-and-conquer"


def test_join_broken_lines_keeps_paragraphs_and_code():
    before = "first half of a\nsentence.\n\n```cpp\nint x;\nint y;\n```\nafter code"
    after = "first half of a sentence.\n\n```cpp\nint x;\nint y;\n```\nafter code"
    assert join_broken_lines(before) == after


def test_join_broken_lines_keeps_markdown_structure():
    before = "## Binary search\nIt halves the\nrange.\n- item one\n- item two"
    after = "## Binary search\nIt halves the range.\n- item one\n- item two"
    assert join_broken_lines(before) == after


def test_repeated_headers_and_page_numbers_are_found_and_removed():
    texts = [
        "Notes - Chapter 1\nBinary search halves the range.\n41",
        "Notes - Chapter 2\nMerge sort is stable.\n57",
        "Notes - Chapter 3\nA heap keeps the minimum on top.\n103",
    ]
    repeated = find_repeated_line_templates(texts)
    assert repeated == {"Notes - Chapter #", "#"}
    assert remove_repeated_lines(texts[1], repeated) == "Merge sort is stable."


def test_collapse_whitespace_keeps_indentation():
    before = "a    b  \n    int  x;\n\n\n\nend"
    after = "a b\n    int x;\n\nend"
    assert collapse_whitespace(before) == after


def test_lowercase():
    assert lowercase("BFS uses a Queue") == "bfs uses a queue"


def test_remove_punctuation_breaks_code_names():
    assert remove_punctuation("std::map and C++").split() == ["std", "map", "and", "C"]


def test_remove_stopwords_drops_not():
    assert remove_stopwords("quick sort is not stable") == "quick sort stable"


def test_stem_words_merges_different_words():
    assert stem_words("sorting sorted sorts") == "sort sort sort"
    assert stem_words("university universe") == "univers univers"


def test_lemmatize_words():
    assert lemmatize_words("the arrays were sorted") == "the array be sort"


def test_normalize_text_levels():
    text = "Quick sort is NOT stable;\nit is fast."
    assert normalize_text(text, "raw") == text
    assert normalize_text(text, "clean") == "Quick sort is NOT stable; it is fast."
    assert normalize_text(text, "lower") == "quick sort is not stable; it is fast."
    assert normalize_text(text, "aggressive_stem") == "quick sort stabl fast"
    assert normalize_text(text, "aggressive_lemma") == "quick sort stable fast"


def test_unknown_level_is_an_error():
    with pytest.raises(ValueError):
        normalize_text("text", "medium")


def test_normalize_corpus_removes_headers_across_documents():
    texts = [
        "Notes - Chapter 1\nBinary search\nhalves the range.\n41",
        "Notes - Chapter 2\nMerge sort is stable.\n57",
    ]
    assert normalize_corpus(texts, "clean") == ["Binary search halves the range.", "Merge sort is stable."]