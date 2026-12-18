# notebooks/omar/normalization/documents.py
"""Load lab documents in the project's Document shape (docs/CONTRACT.md §6)."""
import hashlib
from pathlib import Path
from langchain_core.documents import Document
from agentic_rag.ingestion.metadata import DocMetadata

SAMPLE_SOURCE_ID = "sample"


def make_doc_id(source_id: str, part_name: str) -> str:
    """Return a stable 16-character document id, as CONTRACT.md §6 defines it."""
    fingerprint = (source_id + part_name).encode("utf-8")
    return hashlib.sha1(fingerprint).hexdigest()[:16]


def read_raw_text(file_path: Path) -> str:
    """Read a UTF-8 text file exactly as stored, keeping its original line endings."""
    # newline="" turns off Python's automatic "\r\n" -> "\n" conversion, so raw stays raw.
    with open(file_path, encoding="utf-8", newline="") as text_file:
        return text_file.read()


def load_text_documents(folder: Path) -> list[Document]:
    """Load every .txt file in a folder as one Document, without cleaning anything."""
    documents = []
    for file_path in sorted(folder.glob("*.txt")):
        metadata: DocMetadata = {
            "doc_id": make_doc_id(SAMPLE_SOURCE_ID, file_path.name),
            "source_id": SAMPLE_SOURCE_ID,
            "title": file_path.stem,
            "doc_type": "book",
            "url": "",
            "licence": "synthetic",
        }
        documents.append(Document(page_content=read_raw_text(file_path), metadata=metadata))
    return documents


def pages_to_documents(page_texts: list[str], source_id: str, title: str) -> list[Document]:
    """Turn a parser's per-page texts into Documents: the shape every PDF adapter returns."""
    documents = []
    for page_index, page_text in enumerate(page_texts):
        page_number = page_index + 1  # PDF libraries count pages from 0; people count from 1
        metadata: DocMetadata = {
            "doc_id": make_doc_id(source_id, f"page-{page_number}"),
            "source_id": source_id,
            "title": title,
            "doc_type": "book",
            "url": "",
            "licence": "unknown",
            "page_start": page_number,
            "page_end": page_number,
        }
        documents.append(Document(page_content=page_text, metadata=metadata))
    return documents


def find_missing_metadata(document: Document) -> list[str]:
    """Return the required contract keys this document is missing (empty list = valid)."""
    missing_keys = []
    for required_key in sorted(DocMetadata.__required_keys__):
        if required_key not in document.metadata:
            missing_keys.append(required_key)
    return missing_keys


if __name__ == "__main__":
    from experiment_config import SAMPLE_DIR

    loaded_documents = load_text_documents(SAMPLE_DIR)
    print(f"Loaded {len(loaded_documents)} documents from {SAMPLE_DIR.name}/")
    for loaded_document in loaded_documents:
        missing_keys = find_missing_metadata(loaded_document)
        print(f"  {loaded_document.metadata['title']:<28} missing={missing_keys}")


