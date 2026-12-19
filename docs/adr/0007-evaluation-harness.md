# ADR 0007: Scripted evaluation harness

- **Status:** Accepted
- **Decision owners:** Pipeline 8.1

## Context

Evaluation runs need deterministic, repeatable execution without live API credentials.
The harness must also write the same run-record shape consumed by later metrics stages.

## Decision

Use the API's scripted fake runtime for harness executions, isolate graph threads per
row, auto-resume known pauses, and append one JSON record per row to `docs/results/runs`.

## Consequences

- Harness smoke tests do not require a live model or index.
- Live and baseline comparisons require a separate production-mode harness invocation.
- Run records remain contract-shaped even when a graph raises an error.
