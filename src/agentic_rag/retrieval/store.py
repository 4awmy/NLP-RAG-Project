"""Vector-store and retriever helpers."""
from langchain_chroma import Chroma
from agentic_rag.config import settings
from agentic_rag.llm import get_embeddings

def get_retriever(k: int | None = None):
    store = Chroma(collection_name=settings.collection_name,
                   persist_directory=settings.vector_store_dir, embedding_function=get_embeddings())
    return store.as_retriever(search_kwargs={"k": k or settings.top_k})
