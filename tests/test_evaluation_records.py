from agentic_rag.evaluation.records import RunRecord


def test_run_record_accepts_contract_shaped_value():
    record: RunRecord = {
        "run_id": "run-1",
        "graph": "agentic",
        "row_id": "row-1",
        "split": "held_out",
        "turn": 1,
        "route": "retrieve",
        "help_mode": "hint",
        "hint_level": 0,
        "retry_count": 0,
        "pauses_hit": [],
        "trace": ["router: retrieve/hint (0.95)"],
        "retrieved": [],
        "answer": "Hint.",
        "sources": [],
        "code_check": {},
        "answer_grade": {},
        "low_confidence": False,
        "latency_ms": 1.0,
        "node_latency_ms": {},
        "tokens": {"prompt": 0, "completion": 0},
        "error": "",
    }
    assert record["run_id"] == "run-1"
