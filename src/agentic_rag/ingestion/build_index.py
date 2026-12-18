"""Build and persist the FAISS knowledge-base index."""

import argparse
import json
from pathlib import Path

from langchain_community.vectorstores import FAISS

from agentic_rag.config import settings
from agentic_rag.ingestion.chunking import split_documents
from agentic_rag.ingestion.loaders import load_documents
from agentic_rag.llm import get_embeddings


def build_index(
    source: str | Path = "data/raw",
    embeddings=None,
    persist_dir: str | Path | None = None,
) -> dict:
    persist_dir = Path(persist_dir or settings.index_dir)
    chunks = split_documents(load_documents(source))
    if not chunks:
        raise SystemExit(f"No supported documents found under {source}")

    persist_dir.mkdir(parents=True, exist_ok=True)
    embeddings = embeddings or get_embeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(persist_dir))

    meta = {
        "embedding_model": settings.embed_model,
        "chunk_count": len(chunks),
        "index_type": "faiss",
    }
    (persist_dir / "index_meta.json").write_text(
        json.dumps(meta, indent=2),
        encoding="utf-8",
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="data/raw")
    parser.add_argument("--persist-dir", default=settings.index_dir)
    args = parser.parse_args()
    meta = build_index(args.source, persist_dir=args.persist_dir)
    print(
        f"Indexed {meta['chunk_count']} chunks in {args.persist_dir}"
    )


if __name__ == "__main__":
    main()
