"""Errors shared across indexing and retrieval."""


class AgenticRagError(Exception):
    """Base exception for expected application errors."""


class IndexNotFoundError(AgenticRagError):
    """Raised when the vector index has not been built."""

    def __init__(self) -> None:
        super().__init__("Index not found; run agentic-rag-index")


class IndexModelMismatchError(AgenticRagError):
    """Raised when the index was built with a different embedding model."""

    def __init__(self, model: str) -> None:
        super().__init__(f"Index built with {model}; run agentic-rag-index")
