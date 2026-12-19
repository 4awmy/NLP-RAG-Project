# ADR 0003: Template refusal for out-of-scope requests

- **Status:** Accepted
- **Decision owners:** Pipeline 3.3

## Context

Out-of-scope requests need consistent scope enforcement. An LLM-generated refusal
adds latency and cost, and a user could persuade the model to leave the project scope.

## Decision

The `out_of_scope` branch returns `OUT_OF_SCOPE_MESSAGE` directly in `chat_node`.
It does not call an LLM. The `chat` branch uses `CHAT_PROMPT` for friendly capability
and small-talk replies.

## Consequences

- Refusals are deterministic and inexpensive.
- Template text must remain aligned with project scope.
- Chat replies can still use the configured generator model.
