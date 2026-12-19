"""Embed the chunks and build the FAISS index (stage 2.2, step 4; CLI: `agentic-rag-index`).

Pipeline: load -> limit -> clean -> chunk -> embed (cached, batched, retried) -> FAISS -> atomic save.
The 2.3 retriever (retrieval/store.py) reads what this module writes:
index_dir/index.faiss, index_dir/index.pkl and index_dir/index_meta.json.
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy
import openai
from langchain.embeddings import CacheBackedEmbeddings
from langchain.storage import LocalFileStore
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from agentic_rag import llm
from agentic_rag.config import settings
from agentic_rag.ingestion.chunking import chunk_documents
from agentic_rag.ingestion.clean import CleaningReport, clean_documents
from agentic_rag.ingestion.loaders import load_all

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CACHE_DIR = "data/cache/embeddings"  # gitignored (data/cache/)
META_FILE_NAME = "index_meta.json"

EMBEDDING_BATCH_SIZE = 100
MAX_ATTEMPTS = 5
FIRST_RETRY_DELAY_SECONDS = 2.0  # then 4, 8, 16: the delay doubles after every failure
# Only these errors are worth retrying: they usually go away on their own.
# A module constant, so tests can swap in their own exception class.
RETRYABLE_ERRORS: tuple[type[Exception], ...] = (
    openai.RateLimitError,
    openai.APIConnectionError,
    openai.APITimeoutError,
)
# A vector counts as unit length if its norm is within this distance of 1.
UNIT_LENGTH_TOLERANCE = 1e-3


def load_and_prepare_chunks(
    source_ids: list[str] | None,
    limit: int | None,
    documents: list[Document] | None,
) -> tuple[list[Document], CleaningReport, int]:
    """Load (unless documents are given), apply the limit, clean and chunk; return all three results."""
    if documents is None:
        documents = load_all(source_ids)
    if limit is not None:
        if limit < 1:
            raise ValueError(f"limit must be at least 1, got {limit}")
        documents = documents[:limit]
    cleaned_documents, cleaning_report = clean_documents(documents)
    chunks = chunk_documents(
        cleaned_documents,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    return chunks, cleaning_report, len(documents)


def make_cached_embedder(underlying: Embeddings, cache_dir: str | Path) -> CacheBackedEmbeddings:
    """Wrap the embedder so each text is embedded once and then read from disk on later builds."""
    file_store = LocalFileStore(str(cache_dir))
    # The namespace keeps vectors from different models apart in the same cache folder.
    return CacheBackedEmbeddings.from_bytes_store(
        underlying,
        file_store,
        namespace=settings.embed_model,
    )


def call_with_retry(function: Callable[..., Any], *arguments: Any) -> Any:
    """Call function(*arguments), retrying transient API errors with exponential backoff."""
    delay_seconds = FIRST_RETRY_DELAY_SECONDS
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return function(*arguments)
        except RETRYABLE_ERRORS as error:
            if attempt == MAX_ATTEMPTS:
                raise
            print(
                f"attempt {attempt}/{MAX_ATTEMPTS} failed ({type(error).__name__}); "
                f"retrying in {delay_seconds:.0f} s"
            )
            time.sleep(delay_seconds)
            delay_seconds = delay_seconds * 2


def embed_in_batches(texts: list[str], embedder: Embeddings) -> list[list[float]]:
    """Embed the texts EMBEDDING_BATCH_SIZE at a time, printing progress after each batch."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        batch = texts[start : start + EMBEDDING_BATCH_SIZE]
        batch_vectors = call_with_retry(embedder.embed_documents, batch)
        vectors.extend(batch_vectors)
        print(f"embedded {len(vectors)}/{len(texts)} chunks")
    return vectors


def vectors_are_unit_length(vectors: list[list[float]]) -> bool:
    """True when every vector has length 1 (within UNIT_LENGTH_TOLERANCE)."""
    norms = numpy.linalg.norm(numpy.asarray(vectors, dtype=numpy.float64), axis=1)
    return bool(numpy.all(numpy.abs(norms - 1.0) < UNIT_LENGTH_TOLERANCE))


def build_vector_store(
    chunks: list[Document],
    vectors: list[list[float]],
    embeddings: Embeddings,
) -> FAISS:
    """Put the precomputed vectors into a FAISS index, with chunk metadata and chunk_ids as ids."""
    text_embeddings = []
    metadatas = []
    chunk_ids = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        text_embeddings.append((chunk.page_content, vector))
        metadatas.append(chunk.metadata)
        chunk_ids.append(chunk.metadata["chunk_id"])
    # LangChain's default is IndexFlatL2: exact search by Euclidean distance.
    return FAISS.from_embeddings(
        text_embeddings=text_embeddings,
        embedding=embeddings,
        metadatas=metadatas,
        ids=chunk_ids,
    )


def count_chunks_by(chunks: list[Document], metadata_key: str) -> dict[str, int]:
    """Count the chunks per value of one metadata key, e.g. per doc_type."""
    counts = Counter()
    for chunk in chunks:
        counts[chunk.metadata[metadata_key]] += 1
    return dict(sorted(counts.items()))


def cleaning_report_as_dict(report: CleaningReport) -> dict[str, Any]:
    """Turn the CleaningReport into plain JSON-ready values, plus its summary line."""
    return {
        "documents_in": report.documents_in,
        "documents_out": report.documents_out,
        "dropped_too_short": report.dropped_too_short,
        "dropped_duplicates": report.dropped_duplicates,
        "characters_replaced": dict(report.characters_replaced),
        "summary": report.summary(),
    }


def current_git_commit() -> str:
    """Short hash of the checked-out commit, or "unknown" if git is not available."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return result.stdout.strip() or "unknown"


def build_metadata(
    chunks: list[Document],
    cleaning_report: CleaningReport,
    documents_loaded: int,
    embedding_dimension: int,
    vectors_normalized: bool,
) -> dict[str, Any]:
    """Collect everything index_meta.json records about this build."""
    return {
        "embedding_model": settings.embed_model,  # the 2.3 store checks this exact key
        "embedding_dimension": embedding_dimension,
        "vectors_normalized": vectors_normalized,
        "distance": "euclidean",
        "chunk_count": len(chunks),
        "chunks_by_doc_type": count_chunks_by(chunks, "doc_type"),
        "chunks_by_source_id": count_chunks_by(chunks, "source_id"),
        "documents_loaded": documents_loaded,
        "cleaning": cleaning_report_as_dict(cleaning_report),
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": current_git_commit(),
    }


def write_metadata_file(metadata: dict[str, Any], folder: Path) -> None:
    """Write index_meta.json into the folder (UTF-8, indented)."""
    meta_path = folder / META_FILE_NAME
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")


def sibling_dir(index_dir: Path, suffix: str) -> Path:
    """The folder next to index_dir with a suffix added, e.g. data/index.building."""
    return index_dir.with_name(index_dir.name + suffix)


def swap_into_place(building_dir: Path, index_dir: Path) -> None:
    """Replace index_dir with building_dir, going through index_dir.previous (Windows-safe)."""
    previous_dir = sibling_dir(index_dir, ".previous")
    if previous_dir.exists():
        shutil.rmtree(previous_dir)  # left over from a crash during an earlier swap
    if index_dir.exists():
        # Windows cannot rename onto an existing folder, so move the old index aside first.
        index_dir.rename(previous_dir)
    try:
        building_dir.rename(index_dir)
    except OSError:
        if previous_dir.exists():
            previous_dir.rename(index_dir)  # put the old index back
        raise
    if previous_dir.exists():
        shutil.rmtree(previous_dir)


def save_atomically(vector_store: FAISS, metadata: dict[str, Any], index_dir: Path) -> None:
    """Save into index_dir.building, then swap it in; on any error the old index stays untouched."""
    building_dir = sibling_dir(index_dir, ".building")
    if building_dir.exists():
        shutil.rmtree(building_dir)  # left over from a crashed build
    index_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        vector_store.save_local(str(building_dir))  # writes index.faiss and index.pkl
        write_metadata_file(metadata, building_dir)
        swap_into_place(building_dir, index_dir)
    except BaseException:
        # BaseException, so even Ctrl+C cleans up the half-written folder.
        shutil.rmtree(building_dir, ignore_errors=True)
        raise


def build_index(
    source_ids: list[str] | None = None,
    limit: int | None = None,
    *,
    documents: list[Document] | None = None,
    embeddings: Embeddings | None = None,
    index_dir: str | Path | None = None,
    cache_dir: str | Path | None = None,
) -> dict:
    """Build the FAISS index from the knowledge base and return the metadata it wrote."""
    if documents:
        for document in documents:
            source = Path(str(document.metadata.get("source", ""))).resolve()
            source_parts = [part.lower() for part in source.parts]
            eval_segment = any(
                source_parts[index:index + 2] == ["data", "eval"]
                for index in range(len(source_parts) - 1)
            )
            if eval_segment:
                raise ValueError("Cannot index documents under data/eval/")
    if embeddings is None:
        embeddings = llm.get_embeddings()
    if index_dir is None:
        index_dir = settings.index_dir
    if cache_dir is None:
        cache_dir = DEFAULT_CACHE_DIR

    chunks, cleaning_report, documents_loaded = load_and_prepare_chunks(
        source_ids, limit, documents
    )
    print(cleaning_report.summary())
    print(f"{len(chunks)} chunks to embed")
    if not chunks:
        raise ValueError("No chunks to index: the selected sources produced no text.")

    texts = []
    for chunk in chunks:
        texts.append(chunk.page_content)
    cached_embedder = make_cached_embedder(embeddings, cache_dir)
    vectors = embed_in_batches(texts, cached_embedder)

    vectors_normalized = vectors_are_unit_length(vectors)
    if not vectors_normalized:
        print(
            "warning: the vectors are not unit length, so Euclidean distance "
            "does not rank like cosine similarity"
        )

    # The store keeps the plain embedder: at query time a question is embedded without the cache.
    vector_store = build_vector_store(chunks, vectors, embeddings)
    metadata = build_metadata(
        chunks,
        cleaning_report,
        documents_loaded,
        embedding_dimension=len(vectors[0]),
        vectors_normalized=vectors_normalized,
    )
    save_atomically(vector_store, metadata, Path(index_dir))
    return metadata


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    """Read the command-line flags of agentic-rag-index."""
    parser = argparse.ArgumentParser(
        prog="agentic-rag-index",
        description="Clean, chunk and embed the knowledge base, then build the FAISS index.",
    )
    parser.add_argument("--sources", nargs="+", metavar="ID", help="only these source ids")
    parser.add_argument("--limit", type=int, metavar="N", help="keep only the first N documents")
    parser.add_argument("--index-dir", metavar="PATH", help=f"default: {settings.index_dir}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """CLI entry point: build the index and print a one-line summary."""
    arguments = parse_arguments(argv)
    try:
        embeddings = llm.get_embeddings()
    except RuntimeError as error:
        # The usual cause is a missing LLM_API_KEY; say so plainly instead of a traceback.
        print(f"Cannot build the index: {error}", file=sys.stderr)
        raise SystemExit(1) from None

    index_dir = arguments.index_dir or settings.index_dir
    metadata = build_index(
        arguments.sources,
        arguments.limit,
        embeddings=embeddings,
        index_dir=index_dir,
    )
    print(
        f"Built {index_dir}: {metadata['chunk_count']} chunks from "
        f"{metadata['documents_loaded']} documents, {metadata['embedding_model']} "
        f"({metadata['embedding_dimension']} dimensions), commit {metadata['git_commit']}"
    )


if __name__ == "__main__":
    main()
