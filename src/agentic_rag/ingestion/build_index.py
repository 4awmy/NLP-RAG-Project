"""Build the FAISS index from the knowledge base (CLI: `agentic-rag-index`).

The FAISS build is implemented in stage 2.2. Until then this module only fixes
the public signature from CONTRACT.md §7, so the CLI entry point and other
code can import it.
"""


def build_index(source_ids: list[str] | None = None, limit: int | None = None) -> dict:
    raise NotImplementedError("The FAISS index build is implemented in stage 2.2.")


def main() -> None:
    raise SystemExit("agentic-rag-index is implemented in stage 2.2.")
