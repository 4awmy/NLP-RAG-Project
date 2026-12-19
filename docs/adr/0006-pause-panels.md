# ADR 0006: Web pause panels

- **Status:** Accepted
- **Decision owners:** Pipeline 7.3

## Context

The application has three user-action pauses: clarification, solution choice,
and teaching-assistant review. These pauses need accessible, type-safe UI
components that resume the shared graph through the existing hook.

## Decision

Use separate React components for clarification, solution gate, and review.
The page renders the component matching `pending.kind`, and all resume actions
go through `useTutor.resume` and the existing typed `ResumeValue` contract.

## Consequences

- Pause behavior stays close to the API/SSE contract.
- The student/TA role remains a page concern for review visibility.
- Playwright can exercise each pause in fake mode.
