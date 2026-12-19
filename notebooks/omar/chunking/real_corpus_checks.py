"""Real-corpus checklist for stage 2.2 (build guide 06, section 4), run on the parsed books.

Self-contained: it uses only the production code (load_all, clean_documents, normalize_text)
and writes its findings to docs/results/real_corpus_checks.md.

Checks:
  - non-ASCII characters left after clean_documents (top 30), and surviving ligatures
  - PDF glyph leftovers: unmapped glyphs "(cid:NN)" and private-use characters, per source
  - repeated header/footer lines the 2.1 parser may have missed (digit-templated lines)
  - hyphen line breaks (word-\\nword) left in the text
  - fake tiny code blocks (fenced blocks with 0-2 characters of content)
  - code blocks split in two (a closing fence directly followed by an opening fence)
  - over-segmented headings (sentence fragments marked as ## headings)
  - Markdown table lines
  - idempotency of normalize_text
  - total characters before and after cleaning
  - C++ syntax check (g++ -fsyntax-only) before vs after normalize_text on sample blocks
  - median and maximum document size per source

The compile check NEVER runs any program: g++ is called with -fsyntax-only (no output
file is produced), through subprocess.run with an argument list (no shell) and a timeout.

Run from the repository root:
    .venv/Scripts/python notebooks/omar/chunking/real_corpus_checks.py
    .venv/Scripts/python notebooks/omar/chunking/real_corpus_checks.py --documents-pickle docs.pkl
"""

import argparse
import pickle
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from langchain_core.documents import Document

from agentic_rag.ingestion.clean import clean_documents, normalize_text
from agentic_rag.ingestion.loaders import load_all

REPO_ROOT = Path(__file__).resolve().parents[3]
REPORT_PATH = REPO_ROOT / "docs" / "results" / "real_corpus_checks.md"

LIGATURE_FIRST = 0xFB00  # LATIN SMALL LIGATURE FF
LIGATURE_LAST = 0xFB06  # LATIN SMALL LIGATURE ST
INVISIBLE_CATEGORIES = {"Zs", "Cf", "Mn", "Cc", "Co", "Cs", "Zl", "Zp"}

PRIVATE_USE_FIRST = 0xE000  # Unicode private use area: glyphs with no standard meaning
PRIVATE_USE_LAST = 0xF8FF
UNMAPPED_GLYPH = re.compile(r"\(cid:\d+\)")  # what pdfminer writes for a glyph it cannot map
HYPHEN_BREAK = re.compile(r"\w-\n\w")
HYPHEN_BEFORE_FENCE = re.compile(r"-\n```")
DIGIT_RUN = re.compile(r"\d+")
HEADING_LINE = re.compile(r"^(#{1,6}) (.*)$")
REPEATED_LINE_THRESHOLD = 0.5  # a template in >= 50% of a source's documents is flagged
TINY_CODE_BLOCK_MAX_CHARACTERS = 2
REPEATS_WITHIN_DOCUMENT = 10  # a line seen this often in one chapter is likely a page header
# The gap between two code blocks is only a running page header such as "## Chapter 2. Graphs".
RUNNING_HEADER_GAP = re.compile(r"(#+ )?Chapter \d+\. [^\n]*")

COMPILE_SAMPLE_SIZE = 40
COMPILE_TIMEOUT_SECONDS = 20
CHARACTER_ERROR_MARKERS = ("extended character", "stray")
RANDOM_SEED = 0


# ---------------------------------------------------------------- helpers


def load_documents(documents_pickle: str | None) -> list[Document]:
    """Load the raw documents with load_all(), or from a pickle of them to save ~2 minutes."""
    if documents_pickle is None:
        return load_all()
    with open(documents_pickle, "rb") as pickle_file:
        return pickle.load(pickle_file)


def make_visible(text: str) -> str:
    """Replace invisible characters with <U+XXXX>, so the report file has none of them."""
    output_characters = []
    for character in text:
        is_plain_space_or_newline = character in (" ", "\n")
        if not is_plain_space_or_newline and unicodedata.category(character) in INVISIBLE_CATEGORIES:
            output_characters.append(f"<U+{ord(character):04X}>")
        else:
            output_characters.append(character)
    return "".join(output_characters)


def one_line(text: str, max_length: int = 90) -> str:
    """Show a snippet on one line (newlines as the two characters \\n), cut to max_length."""
    flat_text = make_visible(text).replace("\n", "\\n").replace("|", "\\|").replace("`", "'")
    if len(flat_text) > max_length:
        return flat_text[:max_length] + "..."
    return flat_text


def documents_by_source(documents: list[Document]) -> dict[str, list[Document]]:
    """Group documents by source_id, keeping their order."""
    groups: dict[str, list[Document]] = defaultdict(list)
    for document in documents:
        groups[document.metadata["source_id"]].append(document)
    return dict(groups)


def find_code_blocks(text: str) -> list[dict]:
    """Every ``` fenced block: its language tag, content, and character start/end in the text."""
    blocks = []
    lines = text.split("\n")
    position = 0
    open_block = None
    for line in lines:
        line_start = position
        position += len(line) + 1
        if not line.strip().startswith("```"):
            continue
        if open_block is None:
            open_block = {"language": line.strip()[3:].strip(), "start": line_start, "lines": []}
            open_block["content_start"] = position
            continue
        content = text[open_block["content_start"]:line_start].rstrip("\n")
        blocks.append({
            "language": open_block["language"],
            "content": content,
            "start": open_block["start"],
            "end": line_start + len(line),
        })
        open_block = None
    return blocks


# ---------------------------------------------------------------- the checks


def check_non_ascii(cleaned_documents: list[Document]) -> dict:
    """Count every non-ASCII character left after cleaning, plus surviving ligatures."""
    character_counts: Counter = Counter()
    for document in cleaned_documents:
        for character in document.page_content:
            if ord(character) > 127:
                character_counts[character] += 1
    ligature_counts = {}
    invisible_counts = {}
    for character, count in character_counts.items():
        if LIGATURE_FIRST <= ord(character) <= LIGATURE_LAST:
            ligature_counts[character] = count
        if unicodedata.category(character) in INVISIBLE_CATEGORIES:
            invisible_counts[character] = count
    return {
        "distinct": len(character_counts),
        "total": sum(character_counts.values()),
        "top": character_counts.most_common(30),
        "ligatures": ligature_counts,
        "invisible": invisible_counts,
    }


def check_glyph_leftovers(cleaned_documents: list[Document]) -> dict:
    """Per source: unmapped '(cid:NN)' glyphs and private-use characters, with one example each."""
    unmapped_counts: Counter = Counter()
    private_use_counts: Counter = Counter()
    unmapped_examples = {}
    private_use_examples = {}
    for document in cleaned_documents:
        source_id = document.metadata["source_id"]
        text = document.page_content
        for match in UNMAPPED_GLYPH.finditer(text):
            unmapped_counts[source_id] += 1
            unmapped_examples.setdefault(source_id, text[max(0, match.start() - 60):match.end() + 40])
        for position, character in enumerate(text):
            if PRIVATE_USE_FIRST <= ord(character) <= PRIVATE_USE_LAST:
                private_use_counts[source_id] += 1
                private_use_examples.setdefault(source_id, text[max(0, position - 60):position + 40])
    return {
        "unmapped": unmapped_counts,
        "private_use": private_use_counts,
        "unmapped_examples": unmapped_examples,
        "private_use_examples": private_use_examples,
    }


def check_repeated_lines(cleaned_documents: list[Document]) -> dict[str, dict]:
    """Per source: share of documents containing each digit-templated line (e.g. 'Page <N>')."""
    results = {}
    for source_id, documents in documents_by_source(cleaned_documents).items():
        documents_with_template: Counter = Counter()
        occurrences: Counter = Counter()  # total lines, to tell a running header from a title
        example_line = {}
        for document in documents:
            templates_in_document = set()
            inside_code = False
            for line in document.page_content.split("\n"):
                stripped = line.strip()
                if stripped.startswith("```"):
                    inside_code = not inside_code
                    continue
                if inside_code or not DIGIT_RUN.search(stripped):
                    continue
                template = DIGIT_RUN.sub("<N>", stripped)
                templates_in_document.add(template)
                occurrences[template] += 1
                example_line.setdefault(template, stripped)
            documents_with_template.update(templates_in_document)
        top_templates = []
        for template, count in documents_with_template.most_common(5):
            per_document = occurrences[template] / count
            share = count / len(documents)
            top_templates.append((template, share, example_line[template], per_document))
        flagged = []
        for template, share, example, per_document in top_templates:
            if share >= REPEATED_LINE_THRESHOLD and len(documents) > 1:
                flagged.append((template, share, example, per_document))
        results[source_id] = {"documents": len(documents), "top": top_templates, "flagged": flagged}
    return results


def check_repeated_within_document(cleaned_documents: list[Document]) -> list[tuple]:
    """Non-code lines containing a digit that repeat at least 10 times inside ONE document."""
    findings = []
    for document in cleaned_documents:
        line_counts: Counter = Counter()
        inside_code = False
        for line in document.page_content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("```"):
                inside_code = not inside_code
                continue
            if inside_code or not DIGIT_RUN.search(stripped):
                continue
            line_counts[stripped] += 1
        for line, count in line_counts.most_common(1):
            if count >= REPEATS_WITHIN_DOCUMENT:
                label = document.metadata.get("chapter") or document.metadata["title"]
                findings.append((document.metadata["source_id"], label, line, count))
    return findings


def check_hyphen_breaks(cleaned_documents: list[Document]) -> dict:
    """Count word-\\nword hyphen breaks and '-' just before a code fence, per source."""
    counts: Counter = Counter()
    before_fence_counts: Counter = Counter()
    examples = []
    for document in cleaned_documents:
        source_id = document.metadata["source_id"]
        text = document.page_content
        for match in HYPHEN_BREAK.finditer(text):
            counts[source_id] += 1
            if len(examples) < 5:
                examples.append((source_id, text[max(0, match.start() - 30):match.end() + 30]))
        before_fence_counts[source_id] += len(HYPHEN_BEFORE_FENCE.findall(text))
    return {"counts": counts, "before_fence": before_fence_counts, "examples": examples}


def check_code_blocks(cleaned_documents: list[Document]) -> dict:
    """Count all, tiny (<= 2 chars), back-to-back, and header-split code blocks per source."""
    all_counts: Counter = Counter()
    tiny_counts: Counter = Counter()
    split_counts: Counter = Counter()
    header_split_counts: Counter = Counter()  # two blocks with only a page header between them
    tiny_examples = []
    split_examples = []
    header_split_examples = []
    for document in cleaned_documents:
        source_id = document.metadata["source_id"]
        text = document.page_content
        blocks = find_code_blocks(text)
        for block_index, block in enumerate(blocks):
            all_counts[source_id] += 1
            if len(block["content"].strip()) <= TINY_CODE_BLOCK_MAX_CHARACTERS:
                tiny_counts[source_id] += 1
                # Up to 3 examples, at most one per source, so every affected source shows.
                example_sources = set()
                for example_source, _ in tiny_examples:
                    example_sources.add(example_source)
                if len(tiny_examples) < 3 and source_id not in example_sources:
                    context = text[max(0, block["start"] - 70):block["end"] + 50]
                    tiny_examples.append((source_id, context))
            if block_index == 0:
                continue
            gap_text = text[blocks[block_index - 1]["end"]:block["start"]]
            if gap_text.strip() == "":
                split_counts[source_id] += 1
                if len(split_examples) < 3:
                    previous_block = blocks[block_index - 1]
                    split_examples.append((
                        source_id,
                        text[max(previous_block["end"] - 80, 0):block["start"] + 80],
                    ))
            elif RUNNING_HEADER_GAP.fullmatch(gap_text.strip()):
                header_split_counts[source_id] += 1
                if len(header_split_examples) < 2:
                    previous_block = blocks[block_index - 1]
                    header_split_examples.append((
                        source_id,
                        text[max(previous_block["end"] - 80, 0):block["start"] + 60],
                    ))
    return {
        "all": all_counts,
        "tiny": tiny_counts,
        "split": split_counts,
        "header_split": header_split_counts,
        "header_split_examples": header_split_examples,
        "tiny_examples": tiny_examples,
        "split_examples": split_examples,
    }


def check_headings(cleaned_documents: list[Document]) -> dict[str, dict]:
    """Per source: headings per 10k characters, and how many look like sentence fragments."""
    results = {}
    for source_id, documents in documents_by_source(cleaned_documents).items():
        heading_texts = []
        character_total = 0
        for document in documents:
            character_total += len(document.page_content)
            inside_code = False
            for line in document.page_content.split("\n"):
                if line.strip().startswith("```"):
                    inside_code = not inside_code
                    continue
                match = HEADING_LINE.match(line)
                if match and not inside_code:
                    heading_texts.append(match.group(2).strip())
        fragment_examples = []
        fragment_count = 0
        for heading in heading_texts:
            starts_lowercase = heading[:1].islower()
            is_long = len(heading) > 60
            if starts_lowercase or is_long:
                fragment_count += 1
                if len(fragment_examples) < 3:
                    fragment_examples.append(heading)
        lengths = []
        for heading in heading_texts:
            lengths.append(len(heading))
        results[source_id] = {
            "headings": len(heading_texts),
            "per_10k_characters": 10000 * len(heading_texts) / max(character_total, 1),
            "median_length": statistics.median(lengths) if lengths else 0,
            "fragments": fragment_count,
            "fragment_examples": fragment_examples,
        }
    return results


def check_tables(cleaned_documents: list[Document]) -> dict:
    """Count lines that start with '|' (Markdown table rows) and separator rows, per source."""
    row_counts: Counter = Counter()
    separator_counts: Counter = Counter()
    example = None
    for document in cleaned_documents:
        for line in document.page_content.split("\n"):
            stripped = line.strip()
            if not stripped.startswith("|"):
                continue
            row_counts[document.metadata["source_id"]] += 1
            if re.fullmatch(r"\|[\s:|-]+\|?", stripped):
                separator_counts[document.metadata["source_id"]] += 1
            if example is None:
                example = (document.metadata["source_id"], stripped)
    return {"rows": row_counts, "separators": separator_counts, "example": example}


def check_idempotency(raw_documents: list[Document]) -> dict:
    """normalize_text(normalize_text(x)) == normalize_text(x) for every raw document."""
    failures = []
    for document in raw_documents:
        once = normalize_text(document.page_content)
        if normalize_text(once) != once:
            failures.append(document.metadata["doc_id"])
    return {"checked": len(raw_documents), "failures": failures}


def check_size(raw_documents: list[Document], cleaned_documents: list[Document]) -> dict:
    """Total characters before and after cleaning, and per-source document sizes after."""
    characters_before = 0
    for document in raw_documents:
        characters_before += len(document.page_content)
    characters_after = 0
    for document in cleaned_documents:
        characters_after += len(document.page_content)
    # The same comparison on kept documents only, so dropped duplicates don't inflate it.
    kept_doc_ids = set()
    for document in cleaned_documents:
        kept_doc_ids.add(document.metadata["doc_id"])
    kept_before = 0
    for document in raw_documents:
        if document.metadata["doc_id"] in kept_doc_ids:
            kept_before += len(document.page_content)
    per_source = {}
    for source_id, documents in documents_by_source(cleaned_documents).items():
        sizes = []
        for document in documents:
            sizes.append(len(document.page_content))
        per_source[source_id] = {
            "documents": len(documents),
            "median": statistics.median(sizes),
            "max": max(sizes),
        }
    return {
        "before": characters_before,
        "after": characters_after,
        "kept_before": kept_before,
        "per_source": per_source,
    }


# ---------------------------------------------------------------- C++ compile check


def wrap_for_compiler(code: str, wrapping: str) -> str:
    """Wrap a snippet: "inside" puts it in main after <iostream>; "lenient" is a second try."""
    if wrapping == "inside":
        prelude = "#include <iostream>\nusing namespace std;\n"
        if re.search(r"\bmain\s*\(", code):
            return prelude + code + "\n"
        return prelude + "int main(){\n" + code + "\n}\n"
    # Lenient: the whole standard library, and the code at file level, because function and
    # class definitions cannot go inside main.
    prelude = "#include <bits/stdc++.h>\nusing namespace std;\n"
    if re.search(r"\bmain\s*\(", code):
        return prelude + code + "\n"
    return prelude + code + "\nint main(){}\n"


def compile_syntax_only(
    code: str, wrapping: str, work_dir: Path, file_name: str
) -> tuple[bool, str]:
    """Run g++ -fsyntax-only on the code; return (passed, stderr). Nothing is ever executed."""
    source_path = work_dir / file_name
    source_path.write_text(wrap_for_compiler(code, wrapping), encoding="utf-8")
    arguments = ["g++", "-std=c++17", "-fsyntax-only", str(source_path)]
    try:
        completed = subprocess.run(
            arguments, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=COMPILE_TIMEOUT_SECONDS, check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout"
    return completed.returncode == 0, completed.stderr


def is_character_error(stderr: str) -> bool:
    """True when g++ complains about characters (stray or extended characters)."""
    for marker in CHARACTER_ERROR_MARKERS:
        if marker in stderr:
            return True
    return False


def collect_cpp_blocks(raw_documents: list[Document]) -> list[dict]:
    """Every ```cpp block in the RAW text, with the text normalize_text would make of it."""
    cpp_blocks = []
    for document in raw_documents:
        raw_text = document.page_content
        for block in find_code_blocks(raw_text):
            if block["language"].lower() not in ("cpp", "c++"):
                continue
            fenced_block = "```cpp\n" + block["content"] + "\n```"
            # Normalize the block WITH its fences, as it happens inside a document, then unwrap.
            normalized_lines = normalize_text(fenced_block).split("\n")
            normalized_content = "\n".join(normalized_lines[1:-1])
            cpp_blocks.append({
                "source_id": document.metadata["source_id"],
                "before": block["content"],
                "after": normalized_content,
            })
    return cpp_blocks


def pick_compile_sample(cpp_blocks: list[dict]) -> list[dict]:
    """All blocks that cleaning changes (up to half the sample), then a seeded random fill."""
    changed_blocks = []
    unchanged_blocks = []
    for block in cpp_blocks:
        if block["before"] != block["after"]:
            changed_blocks.append(block)
        else:
            unchanged_blocks.append(block)
    random_generator = random.Random(RANDOM_SEED)
    random_generator.shuffle(changed_blocks)
    random_generator.shuffle(unchanged_blocks)
    sample = changed_blocks[: COMPILE_SAMPLE_SIZE // 2]
    sample.extend(unchanged_blocks[: COMPILE_SAMPLE_SIZE - len(sample)])
    return sample


def check_cpp_compiles(raw_documents: list[Document]) -> dict:
    """Syntax-check sample cpp blocks before and after normalize_text and compare."""
    cpp_blocks = collect_cpp_blocks(raw_documents)
    changed_total = 0
    for block in cpp_blocks:
        if block["before"] != block["after"]:
            changed_total += 1
    result = {"cpp_blocks": len(cpp_blocks), "changed_by_cleaning": changed_total}
    if shutil.which("g++") is None:
        result["skipped"] = "g++ not found on PATH"
        return result

    sample = pick_compile_sample(cpp_blocks)
    tallies = Counter()
    sample_sources: Counter = Counter()
    character_error_examples = []
    with tempfile.TemporaryDirectory() as temporary_dir:
        work_dir = Path(temporary_dir)
        for block_index, block in enumerate(sample):
            sample_sources[block["source_id"]] += 1
            passed_before, stderr_before = compile_syntax_only(
                block["before"], "inside", work_dir, f"before_{block_index}.cpp"
            )
            passed_after, stderr_after = compile_syntax_only(
                block["after"], "inside", work_dir, f"after_{block_index}.cpp"
            )
            passed_before_file_level, _ = compile_syntax_only(
                block["before"], "lenient", work_dir, f"before_file_{block_index}.cpp"
            )
            passed_after_file_level, _ = compile_syntax_only(
                block["after"], "lenient", work_dir, f"after_file_{block_index}.cpp"
            )
            tallies["passed_before_either"] += passed_before or passed_before_file_level
            tallies["passed_after_either"] += passed_after or passed_after_file_level
            tallies["passed_before"] += passed_before
            tallies["passed_after"] += passed_after
            if block["before"] != block["after"]:
                tallies["changed_in_sample"] += 1
            if not passed_before and is_character_error(stderr_before):
                tallies["character_errors_before"] += 1
                if len(character_error_examples) < 3:
                    for line in stderr_before.split("\n"):
                        if is_character_error(line):
                            character_error_examples.append((block["source_id"], line.strip()))
                            break
            if not passed_after and is_character_error(stderr_after):
                tallies["character_errors_after"] += 1
            if passed_before and not passed_after:
                tallies["broken_by_cleaning"] += 1
            if passed_after and not passed_before:
                tallies["fixed_by_cleaning"] += 1
    result.update({
        "sample": len(sample),
        "sample_sources": dict(sample_sources),
        "tallies": dict(tallies),
        "character_error_examples": character_error_examples,
    })
    return result


# ---------------------------------------------------------------- the report


def format_source_counts(counts: Counter, source_ids: list[str]) -> str:
    """'cph 3, ods 0, ...' in a fixed source order."""
    parts = []
    for source_id in source_ids:
        parts.append(f"{source_id} {counts.get(source_id, 0):,}")
    return ", ".join(parts)


def write_report(findings: dict, report_path: Path) -> None:
    """Write all findings as a Markdown report."""
    source_ids = findings["source_ids"]
    lines = [
        "# Real-corpus checks (stage 2.2)",
        "",
        "Generated by `notebooks/omar/chunking/real_corpus_checks.py` on the real parsed corpus "
        "(build guide 06, section 4). Do not edit by hand: re-run the script.",
        "",
        f"- Documents loaded: {findings['documents_in']:,}; after `clean_documents`: "
        f"{findings['documents_out']:,} ({findings['cleaning_summary']})",
        f"- Runtime: {findings['runtime_seconds']:.0f} s",
        "",
    ]

    size = findings["size"]
    removed_share = 100 * (size["before"] - size["after"]) / size["before"]
    kept_removed_share = 100 * (size["kept_before"] - size["after"]) / size["kept_before"]
    lines += [
        "## Size change",
        "",
        "| | characters |",
        "|---|---:|",
        f"| before cleaning (all {findings['documents_in']} documents) | {size['before']:,} |",
        f"| after cleaning | {size['after']:,} |",
        f"| removed, overall | {removed_share:.2f}% |",
        f"| removed, kept documents only (excludes dropped duplicates/short ones) "
        f"| {kept_removed_share:.2f}% |",
        "",
        "| source | documents | median characters | max characters |",
        "|---|---:|---:|---:|",
    ]
    for source_id in source_ids:
        stats = size["per_source"][source_id]
        lines.append(
            f"| {source_id} | {stats['documents']:,} | {stats['median']:,.0f} | {stats['max']:,} |"
        )
    lines.append("")

    idempotency = findings["idempotency"]
    lines += [
        "## Idempotency of `normalize_text`",
        "",
        f"{idempotency['checked'] - len(idempotency['failures'])} / {idempotency['checked']} "
        f"documents give the same text when cleaned twice. Failures: "
        f"{idempotency['failures'] or 'none'}.",
        "",
    ]

    non_ascii = findings["non_ascii"]
    lines += [
        "## Non-ASCII characters after cleaning",
        "",
        f"{non_ascii['distinct']} distinct non-ASCII characters, {non_ascii['total']:,} "
        "occurrences in total. Top 30:",
        "",
        "| character | code point | Unicode name | category | count |",
        "|---|---|---|---|---:|",
    ]
    for character, count in non_ascii["top"]:
        category = unicodedata.category(character)
        shown = "(invisible)" if category in INVISIBLE_CATEGORIES else character
        name = unicodedata.name(character, "UNKNOWN")
        lines.append(f"| {shown} | U+{ord(character):04X} | {name} | {category} | {count:,} |")
    ligature_text = "none"
    if non_ascii["ligatures"]:
        parts = []
        for character, count in non_ascii["ligatures"].items():
            parts.append(f"U+{ord(character):04X} {unicodedata.name(character)} x{count}")
        ligature_text = ", ".join(parts)
    invisible_parts = []
    for character, count in non_ascii["invisible"].items():
        invisible_parts.append(f"U+{ord(character):04X} {unicodedata.name(character, '?')} x{count}")
    lines += [
        "",
        f"- Ligatures U+FB00-U+FB06 surviving cleaning: **{ligature_text}**",
        f"- Invisible characters (Zs/Cf/Mn/Cc/Co) surviving: "
        f"**{', '.join(invisible_parts) or 'none'}**",
        "",
    ]

    glyphs = findings["glyphs"]
    lines += [
        "## PDF glyph leftovers",
        "",
        "`(cid:NN)` is what the PDF text extractor writes when it cannot map a glyph to a "
        "character (often math symbols such as floor/ceiling brackets). Private-use characters "
        "(U+E000-U+F8FF) are font-specific glyphs, for example the pieces of a tall brace in a "
        "multi-line formula.",
        "",
        f"- `(cid:NN)` occurrences: {format_source_counts(glyphs['unmapped'], source_ids)}",
        f"- private-use characters: {format_source_counts(glyphs['private_use'], source_ids)}",
    ]
    for source_id, example in glyphs["unmapped_examples"].items():
        lines.append(f"- `(cid:NN)` example, {source_id}: `{one_line(example, 140)}`")
    for source_id, example in glyphs["private_use_examples"].items():
        lines.append(f"- private-use example, {source_id}: `{one_line(example, 140)}`")
    lines.append("")

    lines += [
        "## Leftover repeated header lines",
        "",
        "Every non-code line containing a digit is turned into a template (digit runs become "
        "`<N>`), and the share of each source's documents containing the template is counted. "
        f"Templates in at least {REPEATED_LINE_THRESHOLD:.0%} of a source's documents are flagged.",
        "",
        "| source | documents | most common template | share of documents | flagged |",
        "|---|---:|---|---:|---|",
    ]
    for source_id in source_ids:
        repeated = findings["repeated_lines"][source_id]
        if repeated["top"]:
            template, share, _, _ = repeated["top"][0]
            flagged_text = "**yes**" if repeated["flagged"] else "no"
            lines.append(
                f"| {source_id} | {repeated['documents']} | `{one_line(template, 60)}` "
                f"| {share:.0%} | {flagged_text} |"
            )
    lines.append("")
    for source_id in source_ids:
        flagged_templates = findings["repeated_lines"][source_id]["flagged"]
        for template, share, example, per_document in flagged_templates:
            lines.append(
                f"- flagged in **{source_id}**: `{one_line(template, 70)}` in {share:.0%} of "
                f"documents, {per_document:.1f} times per document that has it, "
                f"e.g. `{one_line(example, 70)}`"
            )
    lines += [
        "",
        "A running header repeats on every page, so it shows up many times per document. A "
        "template seen about once per document is a chapter title or a repeated sentence.",
        "",
        "The template check above misses a header whose text differs per chapter (such as "
        "'Chapter 2. Data Structures'), so lines are also counted inside each document. Non-code "
        f"lines with a digit that repeat at least {REPEATS_WITHIN_DOCUMENT} times in one document:",
        "",
        "| source | document | line | times in that document |",
        "|---|---|---|---:|",
    ]
    for source_id, label, line, count in findings["repeated_within"]:
        lines.append(f"| {source_id} | {one_line(label, 40)} | `{one_line(line, 60)}` | {count} |")
    if not findings["repeated_within"]:
        lines.append("| (none) | | | |")
    lines.append("")

    hyphens = findings["hyphens"]
    lines += [
        "## Leftover hyphen breaks",
        "",
        f"- `\\w-\\n\\w` matches: {format_source_counts(hyphens['counts'], source_ids)}",
        f"- `-` right before a code fence: "
        f"{format_source_counts(hyphens['before_fence'], source_ids)}",
        "",
    ]
    for source_id, example in hyphens["examples"]:
        lines.append(f"- {source_id}: `{one_line(example)}`")
    lines.append("")

    code = findings["code_blocks"]
    lines += [
        "## Code blocks",
        "",
        "| source | code blocks | tiny (content <= 2 characters) | back-to-back blocks "
        "| blocks with only a page header between them |",
        "|---|---:|---:|---:|---:|",
    ]
    for source_id in source_ids:
        lines.append(
            f"| {source_id} | {code['all'].get(source_id, 0):,} | {code['tiny'].get(source_id, 0):,} "
            f"| {code['split'].get(source_id, 0):,} | {code['header_split'].get(source_id, 0):,} |"
        )
    lines += ["", "Tiny code block examples (text around the block):", ""]
    for source_id, example in code["tiny_examples"]:
        lines.append(f"- {source_id}: `{one_line(example, 160)}`")
    lines += [
        "",
        "Back-to-back blocks: a closing fence followed only by blank lines and then a new "
        "opening fence (one way a code block cut at a page boundary can look). Examples:",
        "",
    ]
    for source_id, example in code["split_examples"]:
        lines.append(f"- {source_id}: `{one_line(example, 160)}`")
    lines += [
        "",
        "Blocks with only a running page header (`Chapter N. Name`) between them: one code "
        "listing that the page break cut in two, with the header left in the middle. Examples:",
        "",
    ]
    for source_id, example in code["header_split_examples"]:
        lines.append(f"- {source_id}: `{one_line(example, 200)}`")
    lines.append("")

    lines += [
        "## Headings",
        "",
        "A heading is flagged as a likely sentence fragment when it starts lowercase or is "
        "longer than 60 characters.",
        "",
        "| source | headings | per 10k characters | median length | likely fragments |",
        "|---|---:|---:|---:|---:|",
    ]
    for source_id in source_ids:
        headings = findings["headings"][source_id]
        fragment_share = headings["fragments"] / max(headings["headings"], 1)
        lines.append(
            f"| {source_id} | {headings['headings']:,} | {headings['per_10k_characters']:.1f} "
            f"| {headings['median_length']:.0f} | {headings['fragments']:,} ({fragment_share:.0%}) |"
        )
    lines.append("")
    for source_id in source_ids:
        for example in findings["headings"][source_id]["fragment_examples"]:
            lines.append(f"- {source_id}: `## {one_line(example, 100)}`")
    lines.append("")

    tables = findings["tables"]
    example_text = "none"
    if tables["example"]:
        example_text = f"{tables['example'][0]}: `{one_line(tables['example'][1], 100)}`"
    lines += [
        "## Markdown table lines",
        "",
        f"- lines starting with `|`: {format_source_counts(tables['rows'], source_ids)}",
        f"- of which separator rows (`|---|`): "
        f"{format_source_counts(tables['separators'], source_ids)}",
        f"- example: {example_text}",
        "",
    ]

    compile_check = findings["compile"]
    lines += [
        "## C++ syntax check before vs after `normalize_text`",
        "",
        f"- ```` ```cpp ```` blocks in the raw corpus: {compile_check['cpp_blocks']:,}; blocks "
        f"that `normalize_text` changes at all: {compile_check['changed_by_cleaning']:,}",
    ]
    if "skipped" in compile_check:
        lines.append(f"- skipped: {compile_check['skipped']}")
    else:
        tallies = compile_check["tallies"]
        sample_size = compile_check["sample"]
        lines += [
            f"- sample: {sample_size} blocks ({tallies.get('changed_in_sample', 0)} that cleaning "
            f"changes, the rest random, seed {RANDOM_SEED}); sources: "
            f"{compile_check['sample_sources']}",
            "- each block is wrapped in `#include <iostream>` + `using namespace std;` (+ "
            "`int main(){...}` around it when it has no `main`; a second, lenient try uses "
            "`#include <bits/stdc++.h>` and puts the code at file level before an empty "
            "`int main(){}`) and checked with "
            "`g++ -std=c++17 -fsyntax-only` (nothing is executed)",
            "",
            "| | before cleaning | after cleaning |",
            "|---|---:|---:|",
            f"| pass, code inside `int main(){{...}}` (as specified) "
            f"| {tallies.get('passed_before', 0)} / {sample_size} "
            f"| {tallies.get('passed_after', 0)} / {sample_size} |",
            f"| pass with either wrapping (inside `main`, or the lenient one) "
            f"| {tallies.get('passed_before_either', 0)} / {sample_size} "
            f"| {tallies.get('passed_after_either', 0)} / {sample_size} |",
            f"| fail because of characters (`stray` / `extended character`), inside `main` "
            f"| {tallies.get('character_errors_before', 0)} "
            f"| {tallies.get('character_errors_after', 0)} |",
            "",
            f"- fixed by cleaning: {tallies.get('fixed_by_cleaning', 0)}; broken by cleaning: "
            f"{tallies.get('broken_by_cleaning', 0)}",
            "- most other failures are not about characters: a snippet uses names defined "
            "elsewhere in the book, or defines functions, which cannot go inside `main`",
        ]
        for source_id, error_line in compile_check["character_error_examples"]:
            lines.append(f"- character error before cleaning ({source_id}): "
                         f"`{one_line(error_line.split(': ', 1)[-1], 120)}`")
    lines.append("")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def parse_arguments() -> argparse.Namespace:
    """Read the command-line flags."""
    parser = argparse.ArgumentParser(description="Run the real-corpus checklist (guide 06 s4).")
    parser.add_argument(
        "--documents-pickle",
        help="pickle of the load_all() documents; default: call load_all() (about 2 minutes)",
    )
    return parser.parse_args()


def main() -> None:
    """Run every check and write docs/results/real_corpus_checks.md."""
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    arguments = parse_arguments()
    start_time = time.perf_counter()
    raw_documents = load_documents(arguments.documents_pickle)
    cleaned_documents, cleaning_report = clean_documents(raw_documents)
    print(cleaning_report.summary())

    source_ids = []
    for document in raw_documents:
        if document.metadata["source_id"] not in source_ids:
            source_ids.append(document.metadata["source_id"])

    findings = {
        "source_ids": source_ids,
        "documents_in": len(raw_documents),
        "documents_out": len(cleaned_documents),
        "cleaning_summary": cleaning_report.summary(),
        "size": check_size(raw_documents, cleaned_documents),
        "idempotency": check_idempotency(raw_documents),
        "non_ascii": check_non_ascii(cleaned_documents),
        "glyphs": check_glyph_leftovers(cleaned_documents),
        "repeated_lines": check_repeated_lines(cleaned_documents),
        "repeated_within": check_repeated_within_document(cleaned_documents),
        "hyphens": check_hyphen_breaks(cleaned_documents),
        "code_blocks": check_code_blocks(cleaned_documents),
        "headings": check_headings(cleaned_documents),
        "tables": check_tables(cleaned_documents),
    }
    print("text checks done; running the g++ syntax checks")
    findings["compile"] = check_cpp_compiles(raw_documents)
    findings["runtime_seconds"] = time.perf_counter() - start_time
    write_report(findings, REPORT_PATH)
    print(f"wrote {REPORT_PATH} in {findings['runtime_seconds']:.0f} s")


if __name__ == "__main__":
    main()
