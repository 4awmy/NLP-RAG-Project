# ADR 0003: Syntax-only C++ verification

- **Status:** Accepted
- **Decision owners:** Pipeline 5.2

## Context

Generated C++ may contain syntax errors and must be checked before delivery,
but running student or generated binaries would create unsafe side effects.

## Decision

Extract C++ fences and run the configured compiler with `-fsyntax-only` in a
temporary directory. Execution never uses a shell, binaries are never run, and
compiler execution has a timeout.

Large blocks over 20,000 characters are rejected, temporary directories are
cleaned automatically, and missing compilers produce a skipped check rather
than a graph failure.

## Consequences

- Syntax checks catch many compiler diagnostics without executing code.
- `-fsyntax-only` cannot verify runtime behavior or all semantic/link issues.
- Missing or timed-out compilers are represented explicitly in `code_check`.
- Hint answers containing code are reported rather than silently checked.
