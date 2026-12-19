# Evaluation datasets

`router.jsonl` contains routing cases. `qa.jsonl` contains in-corpus and held-out QA rows.

- Run `python scripts/validate_eval_datasets.py data/eval/router.jsonl data/eval/qa.jsonl`
  before evaluation.
- Files under `data/eval/heldout/` must never be included in the knowledge index.
- Held-out statements and problem identifiers must not appear in index metadata or chunks.
