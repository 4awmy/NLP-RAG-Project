# ADR 0001: Per-turn and persistent graph state

- **Status:** Accepted
- **Decision owners:** Foundation stage 1.2

## Context

The tutor processes several questions in one conversation. The graph needs to
retain the student's current problem and hint level between turns, but must not
reuse a previous turn's answer, evidence, grading, retry count, or trace.

## Decision

`current_problem` and `hint_level` are persistent fields. `new_turn_input()`
initializes every other per-turn field to its contract default and begins the
trace with a reset marker. The trace reducer consumes that marker to replace
the previous trace; otherwise it appends exactly one line returned by each
node.

Nodes return partial updates rather than copying the full state. This preserves
other nodes' values and makes each node's ownership of state explicit.

## Consequences

- Every new question must start through `new_turn_input()`.
- Resume messages continue the paused graph and do not reset per-turn data.
- Node tests can assert trace order and state ownership independently.
- Persistent memory changes only in the nodes assigned to manage it.
