import json
from pathlib import Path

EVAL_DIR = Path("data/eval")


def load_jsonl(name: str) -> list[dict]:
    rows = []
    for line in (EVAL_DIR / name).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def test_router_dataset_has_sixty_rows_and_required_fields():
    rows = load_jsonl("router.jsonl")
    assert len(rows) == 60
    assert all({"question", "route", "help_mode", "borderline"} <= row.keys() for row in rows)


def test_router_routes_are_contract_values():
    valid_routes = {"chat", "clarify", "retrieve", "out_of_scope"}
    assert all(row["route"] in valid_routes for row in load_jsonl("router.jsonl"))


def test_qa_dataset_has_forty_rows_with_splits():
    rows = load_jsonl("qa.jsonl")
    assert len(rows) == 40
    assert {row["split"] for row in rows} == {"in_corpus", "held_out"}
    assert all({"row_id", "question", "help_mode", "gold_answer"} <= row.keys() for row in rows)
