"""Offline tests for the FAISS index build (stage 2.2, step 4). No network, no API key."""
import json

import pytest
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from agentic_rag.config import settings
from agentic_rag.ingestion import build_index

EXPECTED_META_KEYS = {
    "embedding_model",
    "embedding_dimension",
    "vectors_normalized",
    "distance",
    "chunk_count",
    "chunks_by_doc_type",
    "chunks_by_source_id",
    "documents_loaded",
    "cleaning",
    "chunk_size",
    "chunk_overlap",
    "built_at",
    "git_commit",
}


class CountingEmbeddings(Embeddings):
    """Wraps another embedder and counts how many texts it was asked to embed."""

    def __init__(self, inner: Embeddings) -> None:
        self.inner = inner
        self.texts_embedded = 0

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Count the texts, then let the inner embedder do the work."""
        self.texts_embedded += len(texts)
        return self.inner.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        """Embed one query with the inner embedder."""
        return self.inner.embed_query(text)


class TransientTestError(Exception):
    """Stands in for openai.RateLimitError in the retry tests."""


def make_document(doc_id: str, source_id: str, title: str, body: str) -> Document:
    """A loaded document with every required DocMetadata key."""
    return Document(
        page_content=f"# {title}\n\n{body}",
        metadata={
            "doc_id": doc_id,
            "source_id": source_id,
            "title": title,
            "doc_type": "explanation",
            "url": f"https://example.org/{doc_id}",
            "licence": "CC BY-SA 4.0",
        },
    )


@pytest.fixture
def sample_documents() -> list[Document]:
    """Three small articles from two sources."""
    return [
        make_document(
            "cpa:binary-search",
            "cpa",
            "Binary Search",
            "Binary search halves the search range at every step, so it runs in O(log n) "
            "time on a sorted array. Keep two indices, low and high, and compare the middle.",
        ),
        make_document(
            "cpa:prefix-sums",
            "cpa",
            "Prefix Sums",
            "A prefix sum array stores the running total of the input. Any range sum is "
            "then the difference of two prefix values, computed in constant time.",
        ),
        make_document(
            "cph:bfs",
            "cph",
            "Breadth-First Search",
            "Breadth-first search visits the nodes of a graph in order of their distance "
            "from the start node, using a queue. It finds shortest paths in unweighted graphs.",
        ),
    ]


def run_build(documents, embeddings, tmp_path, **keyword_arguments) -> dict:
    """Build into tmp_path/index with the cache in tmp_path/cache."""
    return build_index.build_index(
        documents=documents,
        embeddings=embeddings,
        index_dir=tmp_path / "index",
        cache_dir=tmp_path / "cache",
        **keyword_arguments,
    )


def load_index(tmp_path, embeddings) -> FAISS:
    """Load the built index back the same way the 2.3 store does."""
    return FAISS.load_local(
        str(tmp_path / "index"), embeddings, allow_dangerous_deserialization=True
    )


def test_build_writes_an_index_that_loads_back(sample_documents, fake_embeddings, tmp_path):
    meta = run_build(sample_documents, fake_embeddings, tmp_path)
    vector_store = load_index(tmp_path, fake_embeddings)

    assert meta["chunk_count"] == 3
    assert vector_store.index.ntotal == meta["chunk_count"]
    stored_ids = set(vector_store.index_to_docstore_id.values())
    assert stored_ids == {"cpa:binary-search:0", "cpa:prefix-sums:0", "cph:bfs:0"}
    stored_chunk = vector_store.docstore.search("cph:bfs:0")
    assert stored_chunk.metadata["chunk_id"] == "cph:bfs:0"
    assert stored_chunk.metadata["section"] == "body"


def test_meta_has_every_key_and_the_configured_model(sample_documents, fake_embeddings, tmp_path):
    meta = run_build(sample_documents, fake_embeddings, tmp_path)
    meta_on_disk = json.loads((tmp_path / "index" / "index_meta.json").read_text(encoding="utf-8"))

    assert set(meta) == EXPECTED_META_KEYS
    assert meta_on_disk == meta
    assert meta["embedding_model"] == settings.embed_model
    assert meta["embedding_dimension"] == 64
    assert meta["distance"] == "euclidean"
    assert meta["chunks_by_doc_type"] == {"explanation": 3}
    assert meta["chunks_by_source_id"] == {"cpa": 2, "cph": 1}
    assert meta["documents_loaded"] == 3
    assert meta["cleaning"]["documents_out"] == 3
    assert "summary" in meta["cleaning"]
    # The fake vectors are random, not unit length: recorded, not fatal.
    assert meta["vectors_normalized"] is False


def test_rebuild_replaces_the_index_and_leaves_no_temp_dirs(
    sample_documents, fake_embeddings, tmp_path
):
    run_build(sample_documents, fake_embeddings, tmp_path)
    second_meta = run_build(sample_documents, fake_embeddings, tmp_path)

    vector_store = load_index(tmp_path, fake_embeddings)
    assert vector_store.index.ntotal == second_meta["chunk_count"] == 3
    assert not (tmp_path / "index.building").exists()
    assert not (tmp_path / "index.previous").exists()


def test_limit_keeps_only_the_first_documents(sample_documents, fake_embeddings, tmp_path):
    meta = run_build(sample_documents, fake_embeddings, tmp_path, limit=1)

    assert meta["documents_loaded"] == 1
    assert meta["chunk_count"] == 1
    assert meta["chunks_by_source_id"] == {"cpa": 1}


def test_failed_build_keeps_the_previous_index(
    sample_documents, fake_embeddings, tmp_path, monkeypatch
):
    run_build(sample_documents, fake_embeddings, tmp_path)

    def broken_write(metadata, folder):
        raise OSError("disk full")

    monkeypatch.setattr(build_index, "write_metadata_file", broken_write)
    with pytest.raises(OSError, match="disk full"):
        run_build(sample_documents[:1], fake_embeddings, tmp_path)

    vector_store = load_index(tmp_path, fake_embeddings)
    assert vector_store.index.ntotal == 3  # the old 3-chunk index, not the failed 1-chunk one
    assert (tmp_path / "index" / "index_meta.json").is_file()
    assert not (tmp_path / "index.building").exists()


def test_retry_recovers_from_a_transient_error(monkeypatch):
    monkeypatch.setattr(build_index, "RETRYABLE_ERRORS", (TransientTestError,))
    sleeps = []
    monkeypatch.setattr(build_index.time, "sleep", sleeps.append)
    calls = []

    def flaky(value):
        calls.append(value)
        if len(calls) < 3:
            raise TransientTestError("rate limited")
        return value * 2

    assert build_index.call_with_retry(flaky, 21) == 42
    assert len(calls) == 3
    assert sleeps == [2.0, 4.0]


def test_retry_gives_up_after_the_last_attempt(monkeypatch):
    monkeypatch.setattr(build_index, "RETRYABLE_ERRORS", (TransientTestError,))
    sleeps = []
    monkeypatch.setattr(build_index.time, "sleep", sleeps.append)

    def always_failing():
        raise TransientTestError("still rate limited")

    with pytest.raises(TransientTestError):
        build_index.call_with_retry(always_failing)
    assert sleeps == [2.0, 4.0, 8.0, 16.0]


def test_retry_does_not_retry_other_errors(monkeypatch):
    monkeypatch.setattr(build_index, "RETRYABLE_ERRORS", (TransientTestError,))
    sleeps = []
    monkeypatch.setattr(build_index.time, "sleep", sleeps.append)
    calls = []

    def broken():
        calls.append(1)
        raise ValueError("bad request")

    with pytest.raises(ValueError):
        build_index.call_with_retry(broken)
    assert len(calls) == 1
    assert sleeps == []


def test_embed_in_batches_covers_every_text(monkeypatch, fake_embeddings):
    monkeypatch.setattr(build_index, "EMBEDDING_BATCH_SIZE", 2)
    counting = CountingEmbeddings(fake_embeddings)
    texts = ["one", "two", "three", "four", "five"]

    vectors = build_index.embed_in_batches(texts, counting)

    assert len(vectors) == 5
    assert counting.texts_embedded == 5
    assert vectors[2] == fake_embeddings.embed_query("three")


def test_second_build_reads_vectors_from_the_cache(sample_documents, fake_embeddings, tmp_path):
    counting = CountingEmbeddings(fake_embeddings)

    run_build(sample_documents, counting, tmp_path)
    assert counting.texts_embedded == 3
    run_build(sample_documents, counting, tmp_path)
    assert counting.texts_embedded == 3  # no new calls: every vector came from the cache


def test_unit_length_check():
    assert build_index.vectors_are_unit_length([[1.0, 0.0], [0.6, 0.8]]) is True
    assert build_index.vectors_are_unit_length([[1.0, 0.0], [3.0, 4.0]]) is False


def test_without_documents_it_loads_the_requested_sources(
    sample_documents, fake_embeddings, tmp_path, monkeypatch
):
    requested = []

    def fake_load_all(source_ids):
        requested.append(source_ids)
        return sample_documents

    monkeypatch.setattr(build_index, "load_all", fake_load_all)
    meta = build_index.build_index(
        ["cpa", "cph"],
        embeddings=fake_embeddings,
        index_dir=tmp_path / "index",
        cache_dir=tmp_path / "cache",
    )

    assert requested == [["cpa", "cph"]]
    assert meta["chunk_count"] == 3


def test_build_with_no_chunks_raises_and_writes_nothing(fake_embeddings, tmp_path):
    with pytest.raises(ValueError, match="No chunks"):
        run_build([], fake_embeddings, tmp_path)
    assert not (tmp_path / "index").exists()


def test_main_without_api_key_prints_a_clear_message(monkeypatch, capsys):
    def missing_key():
        raise RuntimeError("Set LLM_API_KEY in your environment before creating embeddings.")

    monkeypatch.setattr(build_index.llm, "get_embeddings", missing_key)
    with pytest.raises(SystemExit) as exit_info:
        build_index.main([])

    assert exit_info.value.code != 0
    assert "LLM_API_KEY" in capsys.readouterr().err


def test_main_builds_with_the_cli_flags(
    sample_documents, fake_embeddings, tmp_path, monkeypatch, capsys
):
    requested = []

    def fake_load_all(source_ids):
        requested.append(source_ids)
        return sample_documents

    monkeypatch.setattr(build_index, "load_all", fake_load_all)
    monkeypatch.setattr(build_index, "DEFAULT_CACHE_DIR", str(tmp_path / "cache"))
    index_dir = tmp_path / "cli-index"

    build_index.main(["--sources", "cpa", "--limit", "2", "--index-dir", str(index_dir)])

    assert requested == [["cpa"]]
    assert (index_dir / "index.faiss").is_file()
    assert "Built" in capsys.readouterr().out
