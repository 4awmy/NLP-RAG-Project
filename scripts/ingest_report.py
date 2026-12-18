"""Print extraction counts for every source in the knowledge-base manifest."""

import json
import re
from collections import defaultdict

import pdfplumber
from langchain_core.documents import Document

from agentic_rag.ingestion.loaders import RAW_DIR, SOURCES_PATH, load_all


_CPP_FENCE = re.compile(r"^```cpp\s*$", re.MULTILINE)


def main() -> None:
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    documents = load_all()
    documents_by_source: dict[str, list[Document]] = defaultdict(list)
    for document in documents:
        documents_by_source[document.metadata["source_id"]].append(document)

    print(f"{'source':<12} {'pages':>18} {'documents':>10} {'characters':>12} {'C++ blocks':>12}")
    for source in sources:
        source_documents = documents_by_source.get(source["id"], [])
        pages = "-"
        if source["type"] == "pdf":
            pdf_path = RAW_DIR / source["id"] / f"{source['id']}.pdf"
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
            retained_pages = total_pages - len(set(source.get("skip_pages", [])))
            pages = f"{total_pages} ({retained_pages} kept)"
        characters = sum(len(document.page_content) for document in source_documents)
        code_blocks = sum(
            len(_CPP_FENCE.findall(document.page_content))
            for document in source_documents
        )
        print(
            f"{source['id']:<12} {pages:>18} {len(source_documents):>10} "
            f"{characters:>12} {code_blocks:>12}"
        )


if __name__ == "__main__":
    main()
