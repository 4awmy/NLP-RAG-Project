"""Text normalization steps, from safest to most aggressive, plus named levels (stage 2.2 lab)."""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

import spacy
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

# Characters that PDF extraction leaves behind, and what each one should become.
CHARACTER_REPLACEMENTS = {
    "\ufb00": "ff",    # LATIN SMALL LIGATURE FF
    "\ufb01": "fi",    # LATIN SMALL LIGATURE FI
    "\ufb02": "fl",    # LATIN SMALL LIGATURE FL
    "\ufb03": "ffi",   # LATIN SMALL LIGATURE FFI
    "\ufb04": "ffl",   # LATIN SMALL LIGATURE FFL
    "\u00a0": " ",     # NO-BREAK SPACE -> normal space
    "\u00ad": "",      # SOFT HYPHEN -> removed
    "\u200b": "",      # ZERO WIDTH SPACE -> removed
    "\ufeff": "",      # BYTE ORDER MARK -> removed
    "\u201c": '"',     # LEFT DOUBLE QUOTATION MARK
    "\u201d": '"',     # RIGHT DOUBLE QUOTATION MARK
    "\u2018": "'",     # LEFT SINGLE QUOTATION MARK
    "\u2019": "'",     # RIGHT SINGLE QUOTATION MARK
    "\u2212": "-",     # MINUS SIGN -> ASCII hyphen-minus (the minus sign breaks C++ code)
}
# str.maketrans turns the dictionary into a lookup table that .translate() applies in one pass.
CHARACTER_TABLE = str.maketrans(CHARACTER_REPLACEMENTS)


# ---------- 1. Unicode ----------------------------------------------------------------------

def normalize_unicode(text: str, form: str = "NFC") -> str:
    """Apply a Unicode normalization form: NFC is always safe, NFKC also flattens look-alikes."""
    return unicodedata.normalize(form, text)


def replace_special_characters(text: str) -> str:
    """Replace ligatures, invisible characters and typographic quotes using a fixed table."""
    return text.translate(CHARACTER_TABLE)

# ---------- 2. Broken words and broken lines ------------------------------------------------

def fix_hyphenated_line_breaks(text: str) -> str:
    """Re-join words split by a hyphen at the end of a line: 'infor-' + 'mation' -> 'information'."""
    # (\w)-\n(\w): a letter, a hyphen, a newline, a letter. Keep both letters, drop "-\n".
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)


def starts_markdown_block(line: str) -> bool:
    """True for lines that begin their own Markdown block: heading, list item, table row, quote."""
    stripped = line.strip()
    if stripped.startswith(("#", "- ", "* ", "|", ">")):
        return True
    return re.match(r"\d+\. ", stripped) is not None   # a numbered list item like "1. "


def join_broken_lines(text: str) -> str:
    """Join lines split mid-sentence; keep paragraph breaks, code and Markdown structure."""
    output_lines = []
    inside_code_block = False
    for line in text.split("\n"):
        is_fence = line.strip().startswith("```")
        if is_fence:
            inside_code_block = not inside_code_block
        previous_line = output_lines[-1] if output_lines else ""
        can_join = (
            not is_fence
            and not inside_code_block
            and line.strip() != ""
            and previous_line.strip() != ""
            and not previous_line.strip().startswith(("```", "#", "|"))
            and not starts_markdown_block(line)
        )
        if can_join:
            output_lines[-1] = previous_line.rstrip() + " " + line.strip()
        else:
            output_lines.append(line)
    return "\n".join(output_lines)


# ---------- 3. Repeated headers, footers and page numbers -----------------------------------

def line_template(line: str) -> str:
    """Replace every run of digits with '#', so 'Chapter 4' and 'Chapter 7' look the same."""
    return re.sub(r"\d+", "#", line.strip())


def find_repeated_line_templates(texts: list[str], min_document_share: float = 0.5) -> set[str]:
    """Find line templates that appear in at least this share of the documents."""
    document_counts = Counter()
    for text in texts:
        templates_in_this_document = set()
        for line in text.split("\n"):
            if line.strip():
                templates_in_this_document.add(line_template(line))
        document_counts.update(templates_in_this_document)   # count each template once per document
    minimum_documents = max(2, math.ceil(min_document_share * len(texts)))
    repeated_templates = set()
    for template, document_count in document_counts.items():
        if document_count >= minimum_documents:
            repeated_templates.add(template)
    return repeated_templates


def remove_repeated_lines(text: str, repeated_templates: set[str]) -> str:
    """Drop every line whose template is in the repeated set (headers, footers, page numbers)."""
    kept_lines = []
    for line in text.split("\n"):
        if line_template(line) not in repeated_templates:
            kept_lines.append(line)
    return "\n".join(kept_lines)


# ---------- 4. Whitespace -------------------------------------------------------------------

def collapse_whitespace(text: str) -> str:
    """Squash runs of spaces between words, trailing spaces and extra blank lines."""
    # (?<=\S) means "right after a non-space character", so leading indentation is kept.
    text = re.sub(r"(?<=\S)[ \t]{2,}", " ", text)
    stripped_lines = []
    for line in text.split("\n"):
        stripped_lines.append(line.rstrip())
    text = "\n".join(stripped_lines)
    text = re.sub(r"\n{3,}", "\n\n", text)   # 3 or more newlines -> one blank line
    return text.strip()


# ---------- 5-9. Aggressive steps (they change words, not just characters) ------------------

def lowercase(text: str) -> str:
    """Lowercase everything."""
    return text.lower()


def remove_punctuation(text: str) -> str:
    """Replace every character that is not a letter, digit, underscore or space with a space."""
    return re.sub(r"[^\w\s]", " ", text)


@lru_cache(maxsize=1)
def english_stopwords() -> frozenset[str]:
    """NLTK's English stopword list, loaded once."""
    return frozenset(stopwords.words("english"))


def remove_stopwords(text: str) -> str:
    """Drop very common words (the, is, not, ...); returns words separated by single spaces."""
    kept_words = []
    for word in text.split():
        if word not in english_stopwords():
            kept_words.append(word)
    return " ".join(kept_words)


STEMMER = PorterStemmer()


def stem_words(text: str) -> str:
    """Chop each word down to its Porter stem: 'sorting' -> 'sort', 'university' -> 'univers'."""
    stems = []
    for word in text.split():
        stems.append(STEMMER.stem(word))
    return " ".join(stems)


@lru_cache(maxsize=1)
def load_spacy_model():
    """Load spaCy's small English model once; parser and NER are off because we only need lemmas."""
    return spacy.load("en_core_web_sm", disable=["parser", "ner"])


def lemmatize_words(text: str) -> str:
    """Replace each word with its dictionary form: 'were' -> 'be', 'arrays' -> 'array'."""
    lemmas = []
    for token in load_spacy_model()(text):
        if not token.is_space:
            lemmas.append(token.lemma_)
    return " ".join(lemmas)


def clean_text(text: str, repeated_templates: set[str] = frozenset(), unicode_form: str = "NFC") -> str:
    """Fix extraction damage only (steps 1-4), in the order that keeps each step safe."""
    text = text.replace("\r\n", "\n")                 # one kind of line ending first
    text = normalize_unicode(text, unicode_form)
    text = replace_special_characters(text)
    text = remove_repeated_lines(text, repeated_templates)   # before joining lines!
    text = fix_hyphenated_line_breaks(text)
    text = join_broken_lines(text)
    return collapse_whitespace(text)


def normalize_text(text: str, level: str, repeated_templates: set[str] = frozenset()) -> str:
    """Normalize one text to a named level, from 'raw' (untouched) to 'aggressive_lemma'."""
    if level == "raw":
        return text
    if level == "clean_nfkc":
        return clean_text(text, repeated_templates, unicode_form="NFKC")
    cleaned = clean_text(text, repeated_templates)
    if level == "clean":
        return cleaned
    if level == "lower":
        return lowercase(cleaned)
    if level == "aggressive_stem":
        words_only = remove_punctuation(lowercase(cleaned))
        return stem_words(remove_stopwords(words_only))
    if level == "aggressive_lemma":
        lemmas = lemmatize_words(cleaned)   # spaCy tags words best in natural, unstripped sentences
        words_only = remove_punctuation(lowercase(lemmas))
        return remove_stopwords(words_only)
    raise ValueError(f"Unknown normalization level: {level!r}")


def normalize_corpus(texts: list[str], level: str) -> list[str]:
    """Normalize many documents; repeated lines are detected across the whole set first."""
    repeated_templates = find_repeated_line_templates(texts)
    normalized_texts = []
    for text in texts:
        normalized_texts.append(normalize_text(text, level, repeated_templates))
    return normalized_texts