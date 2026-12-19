import json

from agentic_rag.evaluation.records import RunRecord


def test_run_record_is_json_serializable():
    record: RunRecord = {
        "run_id": "r",
        "graph": "baseline",
        "row_id": "q",
        "split": None,
        "turn": 1,
        "route": None,
        "help_mode": None,
        "hint_level": 0,
        "retry_count": 0,
        "pauses_hit": [],
        "trace": [],
        "retrieved": [],
        "answer": "",
        "sources": [],
        "code_check": {},
        "answer_grade": {},
        "low_confidence": False,
        "latency_ms": 0.0,
        "node_latency_ms": {},
        "tokens": {"prompt": 0, "completion": 0},
        "error": "",
    }
    assert json.loads(json.dumps(record))["run_id"] == "r"
