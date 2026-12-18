## Stage

<!-- e.g. [4.2] Document grader. Link the issue: Closes #12 -->

## Hand-off

<!-- What the next stage gets from this PR: functions, state fields, files. Copy the "Hands off" line from docs/PROJECT_PLAN.md and adjust it. -->

## What changed

-

## How to test

```bash
pytest -m "not live and not e2e"
```

<!-- Add anything else the reviewer should run or click. -->

## Screenshots

<!-- UI, trace output or results tables. Delete if not relevant. -->

## Checklist

- [ ] Rebased on `origin/main`
- [ ] `ruff check .` and `pytest -m "not live and not e2e"` pass
- [ ] Tests added for new behaviour
- [ ] Every new node adds exactly one trace line (CONTRACT.md §8)
- [ ] Contract unchanged, or this is a `[contract]` PR with both teammates approving
- [ ] ADR added in `docs/decisions/<stage>-<topic>.md`
