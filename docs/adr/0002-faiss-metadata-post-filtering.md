# ADR 0002: FAISS metadata post-filtering and fetch_k

- **Status:** Accepted
- **Decision owners:** Pipeline 2.3

## Context

FAISS metadata filtering occurs after nearest-neighbour search, so requesting
only `k` candidates can leave fewer than `k` results after filtering.

## Decision

Use FAISS with callable metadata predicates and over-fetch candidates using
`fetch_k=settings.fetch_k`, then return the requested `k`.

## Consequences

- Filtered searches are more likely to return enough documents.
- `fetch_k` does not guarantee `k` matches remain after filtering.
- `index.pkl` is loaded unsafely only for project-built trusted indexes.
- Embedding-model mismatches are rejected using index metadata.
