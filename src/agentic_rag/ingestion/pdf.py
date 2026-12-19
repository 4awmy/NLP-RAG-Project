"""Extract chapter documents and C++ code blocks from book PDFs."""

import hashlib
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Any, Mapping

import pdfplumber
from langchain_core.documents import Document


_MONOSPACE_MARKERS = (
    "mono",
    "courier",
    "consolas",
    "menlo",
    "inconsolata",
    "source code",
    "cmtt",
    "lmmono",
    "tt-kp",
    "typewriter",
)
_PAGE_NUMBER = re.compile(r"^(?:\d+|[-–—]\s*\d+\s*[-–—])$")
_MARGIN_PAGE_NUMBER = re.compile(r"^(?:\d+|[ivxlcdm]+)$", re.IGNORECASE)
_HEADING_NOISE = re.compile(r"\s+#+$")
_RUNNING_CHAPTER_HEADER = re.compile(r"^chapter\s+\d+\.", re.IGNORECASE)
_CPP_SYNTAX = re.compile(
    r"[{};]|#\s*include\b|::|->|\b(?:if|for|while|return|class|struct|template|"
    r"namespace|typedef|using|int|void|auto|bool|char|double|float|long|short|unsigned)\b"
)
_ADJACENT_CPP_BLOCKS = re.compile(
    r"```cpp[ \t]*\r?\n(.*?)\r?\n```[ \t]*(?:\r?\n[ \t]*)+"
    r"```cpp[ \t]*\r?\n(.*?)\r?\n```",
    re.DOTALL,
)


@dataclass(frozen=True)
class _Line:
    page_number: int
    page_height: float
    top: float
    bottom: float
    text: str
    font_size: float
    monospace_ratio: float
    bold_ratio: float
    characters: list[dict[str, Any]]


def _character_text(character: dict[str, Any]) -> str:
    text = character.get("text", "")
    if text.startswith("(cid:") and text.endswith(")") and text[5:-1].isdigit():
        if "lmmathextension" in character.get("fontname", "").lower():
            return {"0": "(", "1": ")"}.get(text[5:-1], "")
        return ""
    return text


def _characters_text(characters: list[dict[str, Any]]) -> str:
    text = ""
    previous: dict[str, Any] | None = None
    for character in characters:
        current_text = _character_text(character)
        if not current_text:
            continue
        if previous is not None and not current_text.isspace():
            previous_text = previous.get("text", "")
            gap = character["x0"] - previous["x1"]
            threshold = max(0.5, min(character["size"], previous["size"]) * 0.2)
            if previous_text and not previous_text.isspace() and gap > threshold:
                text += " "
        text += current_text
        previous = character
    return text


def _strip_margin_page_number(text: str) -> str:
    words = text.split()
    if len(words) > 1 and _MARGIN_PAGE_NUMBER.fullmatch(words[0]):
        words.pop(0)
    if len(words) > 1 and _MARGIN_PAGE_NUMBER.fullmatch(words[-1]):
        words.pop()
    return " ".join(words)


def _make_line(characters: list[dict[str, Any]], page_number: int, page_height: float) -> _Line:
    ordered = sorted(characters, key=lambda character: character["x0"])
    text_characters = [character for character in ordered if _character_text(character)]
    top = min(character["top"] for character in ordered)
    bottom = max(character.get("bottom", character["top"]) for character in ordered)
    font_size = median(character["size"] for character in text_characters)
    text = _characters_text(ordered).strip()
    if top <= page_height * 0.08 or bottom >= page_height * 0.92:
        text = _strip_margin_page_number(text)
    monospace_count = sum(
        any(marker in character.get("fontname", "").lower() for marker in _MONOSPACE_MARKERS)
        for character in text_characters
    )
    bold_count = sum(
        any(marker in character.get("fontname", "").lower() for marker in ("bold", "semibold"))
        for character in text_characters
    )
    return _Line(
        page_number=page_number,
        page_height=page_height,
        top=top,
        bottom=bottom,
        text=text,
        font_size=font_size,
        monospace_ratio=monospace_count / max(1, len(text_characters)),
        bold_ratio=bold_count / max(1, len(text_characters)),
        characters=ordered,
    )


def _page_lines(page: pdfplumber.page.Page, page_number: int) -> list[_Line]:
    characters = sorted(
        (character for character in page.chars if _character_text(character)),
        key=lambda character: (character["top"], character["x0"]),
    )
    clusters: list[list[dict[str, Any]]] = []
    for character in characters:
        if not clusters:
            clusters.append([character])
            continue
        cluster_top = median(item["top"] for item in clusters[-1])
        if abs(character["top"] - cluster_top) <= 2:
            clusters[-1].append(character)
        else:
            clusters.append([character])
    return [_make_line(cluster, page_number, page.height) for cluster in clusters]


def _is_page_number(text: str) -> bool:
    return bool(_PAGE_NUMBER.fullmatch(text.strip()))


def _running_headers(lines_by_page: list[list[_Line]]) -> set[str]:
    occurrences: dict[str, set[int]] = {}
    eligible_pages = len(lines_by_page)
    if not eligible_pages:
        return set()
    for lines in lines_by_page:
        for line in lines:
            text = " ".join(line.text.split()).casefold()
            if not text or _is_page_number(text):
                continue
            if line.top <= line.page_height * 0.08 or line.bottom >= line.page_height * 0.92:
                occurrences.setdefault(text, set()).add(line.page_number)
    return {
        text
        for text, pages in occurrences.items()
        if len(pages) > eligible_pages * 0.5
        or (len(pages) > 1 and _RUNNING_CHAPTER_HEADER.match(text))
    }


def _body_font_size(lines_by_page: list[list[_Line]]) -> float:
    sizes = Counter(
        round(character["size"], 1)
        for lines in lines_by_page
        for line in lines
        if line.monospace_ratio <= 0.7
        for character in line.characters
        if _character_text(character).strip()
    )
    if not sizes:
        sizes = Counter(
            round(character["size"], 1)
            for lines in lines_by_page
            for line in lines
            for character in line.characters
            if _character_text(character).strip()
        )
    if not sizes:
        raise ValueError("PDF contains no extractable text")
    return sizes.most_common(1)[0][0]


def _largest_heading_size(lines_by_page: list[list[_Line]], body_size: float) -> float:
    candidates = [
        line.font_size
        for lines in lines_by_page
        for line in lines
        if line.monospace_ratio <= 0.7
        and (line.bold_ratio > 0.5 or line.font_size >= body_size * 1.2)
    ]
    return max(candidates, default=body_size)


def _format_code_block(lines: list[_Line]) -> str:
    glyph_widths = [
        character["x1"] - character["x0"]
        for line in lines
        for character in line.characters
        if character.get("text", "").strip()
        and any(marker in character.get("fontname", "").lower() for marker in _MONOSPACE_MARKERS)
        and character.get("x1", 0) > character["x0"]
    ]
    if not glyph_widths:
        raise ValueError("Cannot determine monospace character width for a detected code block")
    character_width = median(glyph_widths)
    left_edges = [
        character["x0"]
        for line in lines
        for character in line.characters
        if character.get("text", "").strip()
    ]
    code_left_margin = min(left_edges)

    code_lines = []
    for line in lines:
        visible = [character for character in line.characters if character.get("text", "").strip()]
        if not visible:
            code_lines.append("")
            continue
        indent = max(0, round((min(character["x0"] for character in visible) - code_left_margin) / character_width))
        content = _characters_text(line.characters).rstrip()
        code_lines.append(" " * indent + content.lstrip())
    return "```cpp\n" + "\n".join(code_lines) + "\n```"


def _has_cpp_syntax(lines: list[_Line]) -> bool:
    return any(_CPP_SYNTAX.search(line.text) for line in lines)


def _merge_adjacent_cpp_blocks(text: str) -> str:
    while True:
        merged, count = _ADJACENT_CPP_BLOCKS.subn(
            lambda match: f"```cpp\n{match.group(1)}\n{match.group(2)}\n```",
            text,
        )
        if not count:
            return merged
        text = merged


def _join_paragraph(lines: list[str]) -> str:
    joined = ""
    for line in lines:
        text = line.strip()
        if not text:
            continue
        if joined and joined.endswith("-") and text[0].islower():
            joined = joined[:-1] + text
        elif joined:
            joined += " " + text
        else:
            joined = text
    return joined


def _render_page(
    lines: list[_Line],
    running_headers: set[str],
    body_size: float,
    largest_heading_size: float,
) -> list[str]:
    output: list[str] = []
    paragraph: list[str] = []
    code_block: list[_Line] = []
    previous_line: _Line | None = None

    def flush_paragraph() -> None:
        if paragraph:
            output.append(_join_paragraph(paragraph))
            paragraph.clear()

    def flush_code() -> None:
        if code_block:
            if _has_cpp_syntax(code_block):
                flush_paragraph()
                output.append(_format_code_block(code_block))
            else:
                paragraph.extend(line.text.strip() for line in code_block)
            code_block.clear()

    for index, line in enumerate(lines):
        text = line.text.strip()
        normalized = " ".join(text.split()).casefold()
        if not text or _is_page_number(text):
            if line.monospace_ratio <= 0.7:
                flush_code()
            continue
        if normalized in running_headers:
            continue

        if line.monospace_ratio > 0.7:
            is_short_prose_fragment = len(text) <= 2 and not code_block and bool(paragraph)
            if is_short_prose_fragment:
                next_line = next(
                    (
                        candidate
                        for candidate in lines[index + 1 :]
                        if candidate.text.strip()
                        and not _is_page_number(candidate.text)
                        and " ".join(candidate.text.split()).casefold() not in running_headers
                    ),
                    None,
                )
                is_short_prose_fragment = (
                    next_line is not None and next_line.monospace_ratio <= 0.7
                )
            if not is_short_prose_fragment:
                code_block.append(line)
                previous_line = line
                continue

        flush_code()
        if previous_line and line.top - previous_line.bottom > body_size * 2.0:
            flush_paragraph()

        is_heading = line.bold_ratio > 0.5 or line.font_size >= body_size * 1.2
        if is_heading:
            flush_paragraph()
            level = 1 if line.font_size >= largest_heading_size - 0.4 else 2
            heading = _HEADING_NOISE.sub("", text)
            output.append(f"{'#' * level} {heading}")
        else:
            paragraph.append(text)
        previous_line = line

    flush_code()
    flush_paragraph()
    return output


def _chapter_documents(markdown_pages: list[tuple[int, list[str]]]) -> list[tuple[str, str, int, int]]:
    chapters: list[tuple[str, list[str], int, int]] = []
    current_name = "Introduction"
    current_lines: list[str] = []
    current_start: int | None = None
    current_end: int | None = None

    def flush() -> None:
        nonlocal current_lines, current_start, current_end
        content = "\n\n".join(line for line in current_lines if line.strip()).strip()
        if content and current_start is not None and current_end is not None:
            chapters.append((current_name, current_lines[:], current_start, current_end))
        current_lines = []
        current_start = None
        current_end = None

    for page_number, lines in markdown_pages:
        for line in lines:
            if line.startswith("# "):
                flush()
                current_name = line[2:].strip()
            if current_start is None:
                current_start = page_number
            current_end = page_number
            current_lines.append(line)

    flush()
    return [
        (
            name,
            _merge_adjacent_cpp_blocks(
                "\n\n".join(line for line in lines if line.strip())
            ).strip(),
            start,
            end,
        )
        for name, lines, start, end in chapters
    ]


def load_pdf_documents(
    pdf_path: str | Path,
    source: Mapping[str, Any],
) -> list[Document]:
    """Parse a book PDF into one LangChain document per top-level chapter."""
    pdf_path = Path(pdf_path)
    skip_pages = set(source.get("skip_pages", []))
    with pdfplumber.open(pdf_path) as pdf:
        page_count = len(pdf.pages)
        invalid_pages = sorted(page for page in skip_pages if page < 1 or page > page_count)
        if invalid_pages:
            raise ValueError(f"skip_pages for {source['id']} outside PDF page range: {invalid_pages}")

        lines_by_page = [
            _page_lines(page, page_number)
            for page_number, page in enumerate(pdf.pages, start=1)
            if page_number not in skip_pages
        ]
        body_size = _body_font_size(lines_by_page)
        largest_heading_size = _largest_heading_size(lines_by_page, body_size)
        running_headers = _running_headers(lines_by_page)
        pages = [
            (lines[0].page_number, _render_page(lines, running_headers, body_size, largest_heading_size))
            for lines in lines_by_page
            if lines
        ]

    source_id = source["id"]
    documents = []
    for chapter, page_content, page_start, page_end in _chapter_documents(pages):
        digest = hashlib.sha1(f"{source_id}{chapter}".encode("utf-8")).hexdigest()[:16]
        documents.append(
            Document(
                page_content=page_content,
                metadata={
                    "doc_id": digest,
                    "source_id": source_id,
                    "title": source["title"],
                    "doc_type": source["doc_type"],
                    "url": source["url"],
                    "licence": source["licence"],
                    "chapter": chapter,
                    "page_start": page_start,
                    "page_end": page_end,
                },
            )
        )
    return documents
