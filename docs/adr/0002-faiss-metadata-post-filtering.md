# ADR 0002: FAISS metadata post-filtering and fetch_k

- **Status:** Accepted
- **Decision owners:** Pipeline 2.3

## Context

The project needs filtered retrieval for sections and document types. FAISS
returns nearest neighbours and applies metadata filtering, so a small final
candidate set can contain fewer than the requested documents.

## Decision

Use FAISS locally for the knowledge-base index. Metadata filters are callable
predicates applied to retrieved documents, and retrievers over-fetch with
`fetch_k=settings.fetch_k` before applying the final `k`.

## Consequences

- Filtered searches are more likely to return `k` documents.
- `fetch_k` can be larger than `k` and does not guarantee `k` matches.
- Only our own project-built `index.pkl` should be loaded unsafely.
- Embedding-model changes require rebuilding and reject mismatched indexes.
