"""CLI to embed source files and persist a Chroma index."""
import argparse
from pathlib import Path
from langchain_chroma import Chroma
from agentic_rag.config import settings
from agentic_rag.ingestion.chunking import split_documents
from agentic_rag.ingestion.loaders import load_documents
from agentic_rag.llm import get_embeddings

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="data/raw")
    parser.add_argument("--persist-dir", default=settings.vector_store_dir)
    args = parser.parse_args()
    chunks = split_documents(load_documents(args.source))
    if not chunks:
        raise SystemExit(f"No supported documents found under {args.source}")
    Path(args.persist_dir).mkdir(parents=True, exist_ok=True)
    Chroma.from_documents(chunks, get_embeddings(), collection_name=settings.collection_name,
                          persist_directory=args.persist_dir)
    print(f"Indexed {len(chunks)} chunks in {args.persist_dir}")

if __name__ == "__main__":
    main()
