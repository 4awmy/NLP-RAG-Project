import json

import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document

from agentic_rag.config import settings
from agentic_rag.ingestion.build_index import build_index
from agentic_rag.retrieval import store


class FakeEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [[float(len(text)), 1.0, 0.0] for text in texts]

    def embed_query(self, text):
        return [float(len(text)), 1.0, 0.0]


@pytest.fixture
def faiss_index(tmp_path, monkeypatch):
    original_embed_model = settings.embed_model
    original_index_dir = settings.index_dir
    object.__setattr__(settings, "embed_model", "fake-embeddings")
    object.__setattr__(settings, "index_dir", str(tmp_path))

    monkeypatch.setattr(
        "agentic_rag.ingestion.build_index.load_documents",
        lambda source: [
            Document(
                "Linked lists connect nodes through pointers.",
                metadata={
                    "title": "Linked lists",
                    "section": "body",
                    "doc_type": "explanation",
                },
            ),
            Document(
                "The solution uses a single pass and two pointers.",
                metadata={
                    "title": "Problem solution",
                    "section": "solution",
                    "doc_type": "problem",
                },
            ),
        ],
    )
    monkeypatch.setattr(
        "agentic_rag.ingestion.build_index.get_embeddings",
        lambda: FakeEmbeddings(),
    )
    monkeypatch.setattr(store.llm, "get_embeddings", lambda: FakeEmbeddings())
    build_index("tests/data", embeddings=FakeEmbeddings(), persist_dir=tmp_path)
    store.get_vectorstore.cache_clear()
    yield tmp_path
    store.get_vectorstore.cache_clear()
    object.__setattr__(settings, "embed_model", original_embed_model)
    object.__setattr__(settings, "index_dir", original_index_dir)


def test_filtered_retriever_excludes_solution(faiss_index):
    retriever = store.get_retriever(
        k=1,
        exclude_sections=["solution"],
        doc_types=["explanation", "problem"],
    )
    documents = retriever.invoke("linked pointers")
    assert len(documents) == 1
    assert all(document.metadata["section"] != "solution" for document in documents)


def test_index_meta_records_embedding_model(faiss_index):
    metadata = json.loads((faiss_index / "index_meta.json").read_text())
    assert metadata["embedding_model"] == "fake-embeddings"
