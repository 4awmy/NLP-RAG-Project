import json
from pathlib import Path

from agentic_rag.evaluation.harness import run


def test_harness_writes_valid_fake_records(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dataset = Path("qa.jsonl")
    dataset.write_text(
        "\n".join([
            json.dumps({"row_id": "q1", "question": "Explain binary search.", "split": "in_corpus"}),
            json.dumps({"row_id": "q2", "question": "Give me a hint.", "split": "held_out"}),
            json.dumps({"row_id": "q3", "question": "Hello", "split": "in_corpus"}),
        ]),
        encoding="utf-8",
    )

    run_id = run("agentic", str(dataset), limit=3)
    records = [
        json.loads(line)
        for line in (tmp_path / "docs/results/runs" / f"{run_id}.jsonl").read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert len(records) == 3
    assert {record["row_id"] for record in records} == {"q1", "q2", "q3"}
    assert all(record["run_id"] == run_id for record in records)
