# ADR 0004: Separate clarification generation from user pauses

- **Status:** Accepted
- **Decision owners:** Routing stage 3.2

## Context

LangGraph restarts an interrupted node when the graph resumes. If one node both
calls the language model and pauses for user input, resuming would repeat that
model call.

## Decision

Use `make_clarifying_question` to generate and store the clarification question,
then `ask_user` to emit the clarification interrupt and append the user's reply
to the question on resume. The solution gate is a separate interrupt-only node.
An unrecognized gate response defaults to hint mode.

## Consequences

- Clarification generation runs once even when the graph pauses and resumes.
- Paused flows require a checkpointer and a stable thread ID.
- `MemorySaver` tests cover the pause payloads, resume values, and default gate
  behavior.
