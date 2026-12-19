"""Split cleaned documents into chunks with ChunkMetadata and contextual headers."""

from dataclasses import dataclass
from functools import lru_cache
import re

import tiktoken
from langchain_core.documents import Document
from langchain_text_splitters import (
    Language,
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from agentic_rag.config import settings
from agentic_rag.graph.state import Section


MIN_CHUNK_CHARACTERS = 50
HEADER_SEPARATOR = " \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK} "
TOKEN_ENCODING_NAME = "cl100k_base"  # the tokenizer of text-embedding-3-small

# Problem file headings (CONTRACT.md section 12.1), in order, mapped to their `section` value.
PROBLEM_SECTION_HEADINGS: dict[str, Section] = {
    "Statement": "statement",
    "Hint 1": "hint_1",
    "Hint 2": "hint_2",
    "Hint 3": "hint_3",
    "Solution": "solution",
    "Explanation": "explanation",
}

# Markdown heading levels the header splitter cuts on, and the metadata key for each.
HEADINGS_TO_SPLIT_ON = [("#", "heading_1"), ("##", "heading_2"), ("###", "heading_3")]

_FRONT_MATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", re.DOTALL)
_CODE_BLOCK_PLACEHOLDER = "@@CODE_BLOCK_{index}@@"
_SPLITTER_PARAGRAPH_BREAK = "  \n"  # what MarkdownHeaderTextSplitter puts between paragraphs
# LangChain's Markdown list cuts at "```\n", i.e. just BEFORE a closing fence, which always
# leaves the fence open. This regex cuts at the newline just AFTER a closing fence line.
_LANGCHAIN_FENCE_SEPARATOR = "```\n"
_AFTER_CLOSING_FENCE_SEPARATOR = r"(?<=\n```)\n"


@dataclass(frozen=True)
class _DraftChunk:
    """One chunk's text and labels, before the metadata and header are added."""

    section: Section
    heading: str
    text: str


def contextual_header(metadata: dict) -> str:
    """Join the non-empty title, chapter and heading with the header separator."""
    parts = []
    for key in ("title", "chapter", "heading"):
        part = str(metadata.get(key) or "").strip()
        if not part:
            continue
        # Articles often have heading == title; repeating it adds nothing.
        if parts and parts[-1] == part:
            continue
        parts.append(part)
    return HEADER_SEPARATOR.join(parts)


@lru_cache(maxsize=1)
def _token_encoder() -> tiktoken.Encoding:
    """Load the cl100k_base encoder once and reuse it."""
    return tiktoken.get_encoding(TOKEN_ENCODING_NAME)


def count_tokens(text: str) -> int:
    """Count the tokens in text the way the embedding model counts them."""
    return len(_token_encoder().encode(text))


def _is_fence_line(line: str) -> bool:
    """Tell whether a line opens or closes a ``` code fence."""
    return line.strip().startswith("```")


def _count_fence_lines(text: str) -> int:
    """Count the ``` fence lines in text."""
    fence_count = 0
    for line in text.split("\n"):
        if _is_fence_line(line):
            fence_count += 1
    return fence_count


def _strip_front_matter(text: str) -> str:
    """Remove a leading YAML front matter block (--- ... ---) if there is one."""
    return _FRONT_MATTER.sub("", text, count=1).strip()


def _problem_drafts(document: Document) -> list[_DraftChunk]:
    """Cut a problem file into exactly one draft per problem section, in order."""
    text = _strip_front_matter(document.page_content)
    drafts: list[_DraftChunk] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    in_code_block = False

    for line in text.split("\n"):
        if _is_fence_line(line):
            in_code_block = not in_code_block
        heading_text = line.strip()[3:].strip() if line.strip().startswith("## ") else ""
        if not in_code_block and heading_text in PROBLEM_SECTION_HEADINGS:
            if current_heading is not None:
                section = PROBLEM_SECTION_HEADINGS[current_heading]
                drafts.append(_DraftChunk(section, current_heading, "\n".join(current_lines).strip()))
            current_heading = heading_text
            current_lines = [line]
            continue
        # Lines before the first section heading (e.g. a "# Title") are not a section.
        if current_heading is not None:
            current_lines.append(line)

    if current_heading is not None:
        section = PROBLEM_SECTION_HEADINGS[current_heading]
        drafts.append(_DraftChunk(section, current_heading, "\n".join(current_lines).strip()))

    found_headings = []
    for draft in drafts:
        found_headings.append(draft.heading)
    expected_headings = list(PROBLEM_SECTION_HEADINGS)
    if found_headings != expected_headings:
        raise ValueError(
            f"Problem {document.metadata.get('doc_id')} ({document.metadata.get('title')}) "
            f"must have the headings {expected_headings} in order, found {found_headings}"
        )
    return drafts


def _protect_code_blocks(text: str) -> tuple[str, list[str]]:
    """Replace each fenced code block with a one-line placeholder; return the text and the blocks."""
    output_lines: list[str] = []
    code_blocks: list[str] = []
    block_lines: list[str] = []
    in_code_block = False

    for line in text.split("\n"):
        if not in_code_block and _is_fence_line(line):
            in_code_block = True
            block_lines = [line]
            continue
        if in_code_block:
            block_lines.append(line)
            if _is_fence_line(line):
                in_code_block = False
                output_lines.append(_CODE_BLOCK_PLACEHOLDER.format(index=len(code_blocks)))
                code_blocks.append("\n".join(block_lines))
            continue
        output_lines.append(line)

    # A fence that never closes runs to the end of the text.
    if in_code_block:
        output_lines.append(_CODE_BLOCK_PLACEHOLDER.format(index=len(code_blocks)))
        code_blocks.append("\n".join(block_lines))
    return "\n".join(output_lines), code_blocks


def _restore_code_blocks(text: str, code_blocks: list[str]) -> str:
    """Put the original code blocks back in place of their placeholders."""
    for index, code_block in enumerate(code_blocks):
        text = text.replace(_CODE_BLOCK_PLACEHOLDER.format(index=index), code_block)
    return text


def _deepest_heading(header_metadata: dict) -> str:
    """Return the deepest heading found by the header splitter, or "" if none."""
    for _, key in reversed(HEADINGS_TO_SPLIT_ON):
        if header_metadata.get(key):
            return header_metadata[key]
    return ""


def _split_by_headings(text: str) -> list[tuple[str, str]]:
    """Split Markdown at #, ## and ### headings into (heading, text) pieces."""
    protected_text, code_blocks = _protect_code_blocks(text)
    splitter = MarkdownHeaderTextSplitter(HEADINGS_TO_SPLIT_ON, strip_headers=False)
    pieces = []
    for piece in splitter.split_text(protected_text):
        # The splitter joins paragraphs with "  \n"; turn those back into blank lines.
        piece_text = piece.page_content.replace(_SPLITTER_PARAGRAPH_BREAK, "\n\n")
        piece_text = _restore_code_blocks(piece_text, code_blocks)
        pieces.append((_deepest_heading(piece.metadata), piece_text))
    return pieces


def _merge_small_pieces(pieces: list[tuple[str, str]], chunk_size: int) -> list[tuple[str, str]]:
    """Join consecutive small heading pieces while the result still fits in chunk_size.

    Why: some parsed books are over-segmented. The PDF parser marks sentence fragments
    as headings (e.g. "## Time Complexity: O(n) best ..." in a3c5), so splitting at every
    heading gives hundreds of tiny chunks with almost no context. Merging them back up
    to chunk_size keeps every heading line in the text, but gives each chunk enough
    context. The merged piece keeps the heading of its first piece.
    """
    merged_pieces: list[tuple[str, str]] = []
    for heading, text in pieces:
        if merged_pieces:
            previous_heading, previous_text = merged_pieces[-1]
            fits = len(previous_text) + len("\n\n") + len(text) <= chunk_size
            # Only join pieces whose code fences are all closed, so no fence is left open.
            fences_closed = _count_fence_lines(previous_text) % 2 == 0 and _count_fence_lines(text) % 2 == 0
            if fits and fences_closed:
                merged_pieces[-1] = (previous_heading, previous_text + "\n\n" + text)
                continue
        merged_pieces.append((heading, text))
    return merged_pieces


def _merge_open_code_fences(source_text: str, splits: list[Document]) -> list[str]:
    """Merge each split that leaves a code fence open with the following splits."""
    merged_texts = []
    index = 0
    while index < len(splits):
        start = splits[index].metadata["start_index"]
        end = start + len(splits[index].page_content)
        merged_text = source_text[start:end]
        while _count_fence_lines(merged_text) % 2 == 1 and index + 1 < len(splits):
            index += 1
            # Cut from the source text, so the overlap between splits is not repeated.
            end = splits[index].metadata["start_index"] + len(splits[index].page_content)
            merged_text = source_text[start:end]
        merged_texts.append(merged_text)
        index += 1
    return merged_texts


def _markdown_separators() -> list[str]:
    """LangChain's Markdown separators, but cutting after a closing fence instead of before it."""
    separators = []
    for separator in RecursiveCharacterTextSplitter.get_separators_for_language(Language.MARKDOWN):
        if separator == _LANGCHAIN_FENCE_SEPARATOR:
            separators.append(_AFTER_CLOSING_FENCE_SEPARATOR)
        else:
            separators.append(separator)
    return separators


def _split_by_size(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text into pieces of at most chunk_size characters, never inside a code fence."""
    splitter = RecursiveCharacterTextSplitter(
        separators=_markdown_separators(),
        is_separator_regex=True,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    splits = splitter.create_documents([text])
    return _merge_open_code_fences(text, splits)


def _guideline_drafts(document: Document, chunk_size: int, chunk_overlap: int) -> list[_DraftChunk]:
    """Keep a guideline rule whole, splitting it by size only when it is too long."""
    text = document.page_content.strip()
    heading = document.metadata.get("title", "")
    if len(text) <= chunk_size:
        return [_DraftChunk("body", heading, text)]
    drafts = []
    for piece_text in _split_by_size(text, chunk_size, chunk_overlap):
        drafts.append(_DraftChunk("body", heading, piece_text))
    return drafts


def _book_drafts(document: Document, chunk_size: int, chunk_overlap: int) -> list[_DraftChunk]:
    """Split a book chapter or article by headings, merge small pieces, then split by size."""
    pieces = _merge_small_pieces(_split_by_headings(document.page_content), chunk_size)
    drafts = []
    for heading, section_text in pieces:
        for piece_text in _split_by_size(section_text, chunk_size, chunk_overlap):
            drafts.append(_DraftChunk("body", heading, piece_text))
    return drafts


def _drop_tiny_drafts(drafts: list[_DraftChunk]) -> list[_DraftChunk]:
    """Drop drafts shorter than MIN_CHUNK_CHARACTERS, unless that would drop them all."""
    kept_drafts = []
    for draft in drafts:
        if len(draft.text) >= MIN_CHUNK_CHARACTERS:
            kept_drafts.append(draft)
    # Never lose a whole document: if every draft is tiny, keep them all.
    if not kept_drafts:
        return drafts
    return kept_drafts


def _document_drafts(document: Document, chunk_size: int, chunk_overlap: int) -> list[_DraftChunk]:
    """Pick the splitting rule for the document's doc_type."""
    doc_type = document.metadata["doc_type"]
    if doc_type == "problem":
        # Problem sections are never split further and never dropped.
        return _problem_drafts(document)
    if doc_type == "guideline":
        return _drop_tiny_drafts(_guideline_drafts(document, chunk_size, chunk_overlap))
    if doc_type in ("book", "explanation"):
        return _drop_tiny_drafts(_book_drafts(document, chunk_size, chunk_overlap))
    raise ValueError(f"Unknown doc_type {doc_type!r} for document {document.metadata.get('doc_id')}")


def _make_chunk(document: Document, draft: _DraftChunk, chunk_index: int) -> Document:
    """Build the final chunk Document: header + text, with every ChunkMetadata key."""
    metadata = dict(document.metadata)
    metadata["chunk_id"] = f"{metadata['doc_id']}:{chunk_index}"
    metadata["chunk_index"] = chunk_index
    metadata["section"] = draft.section
    metadata["heading"] = draft.heading
    metadata["n_tokens"] = count_tokens(draft.text)
    metadata["display_text"] = draft.text
    page_content = contextual_header(metadata) + "\n\n" + draft.text
    return Document(page_content=page_content, metadata=metadata)


def chunk_documents(
    documents: list[Document],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Document]:
    """Split documents into chunks by doc_type; every chunk carries ChunkMetadata."""
    if chunk_size is None:
        chunk_size = settings.chunk_size
    if chunk_overlap is None:
        chunk_overlap = settings.chunk_overlap

    chunks = []
    for document in documents:
        drafts = _document_drafts(document, chunk_size, chunk_overlap)
        for chunk_index, draft in enumerate(drafts):
            chunks.append(_make_chunk(document, draft, chunk_index))
    return chunks
