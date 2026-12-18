"""Load and normalize supported source documents."""
from pathlib import Path
from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document

SUPPORTED = {".txt", ".md"}

def load_documents(source: str | Path) -> list[Document]:
    path = Path(source)
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.suffix.lower() in SUPPORTED)
    docs = []
    for file in files:
        if file.suffix.lower() not in SUPPORTED:
            continue
        doc = TextLoader(str(file), encoding="utf-8").load()[0]
        text = "\n".join(line.rstrip() for line in doc.page_content.splitlines()).strip()
        if text:
            doc.page_content = text
            doc.metadata["source"] = str(file)
            docs.append(doc)
    return docs


def load_all(source_ids: list[str] | None = None) -> list[Document]:
    """Compatibility hand-off used while source-id loading is completed."""
    if not source_ids:
        return load_documents("data/raw")

    documents = []
    for source_id in source_ids:
        path = Path(source_id)
        if path.exists():
            documents.extend(load_documents(path))
        else:
            documents.extend(load_documents(Path("data/raw") / source_id))
    return documents
