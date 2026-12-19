# Evaluation harness

Run scripted fake-mode evaluations with:

```bash
agentic-rag-eval run --graph agentic --dataset data/eval/qa.jsonl
agentic-rag-eval run --graph baseline --dataset data/eval/qa.jsonl --split held_out --limit 20
```

Records are written to `docs/results/runs/<run_id>.jsonl`. Validate datasets before running:

```bash
python scripts/validate_eval_datasets.py data/eval/router.jsonl data/eval/qa.jsonl
python scripts/check_heldout_leakage.py
```
