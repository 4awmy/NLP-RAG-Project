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


def test_harness_filters_split_and_limit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dataset = Path("qa.jsonl")
    dataset.write_text(
        "\n".join([
            json.dumps({"row_id": "a", "question": "A", "split": "in_corpus"}),
            json.dumps({"row_id": "b", "question": "B", "split": "held_out"}),
            json.dumps({"row_id": "c", "question": "C", "split": "held_out"}),
        ]),
        encoding="utf-8",
    )

    run_id = run("agentic", str(dataset), split="held_out", limit=1)
    run_path = tmp_path / "docs/results/runs" / f"{run_id}.jsonl"
    records = [json.loads(line) for line in run_path.read_text().splitlines()]

    assert [record["row_id"] for record in records] == ["b"]


def test_harness_rejects_invalid_arguments(tmp_path):
    dataset = tmp_path / "qa.jsonl"
    dataset.write_text("", encoding="utf-8")

    import pytest

    with pytest.raises(ValueError):
        run("invalid", str(dataset))


def test_baseline_harness_writes_records(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dataset = Path("qa.jsonl")
    dataset.write_text(
        json.dumps({"row_id": "baseline", "question": "Explain binary search.", "split": "in_corpus"}),
        encoding="utf-8",
    )

    run_id = run("baseline", str(dataset), limit=1)
    records = [
        json.loads(line)
        for line in (tmp_path / "docs/results/runs" / f"{run_id}.jsonl").read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert len(records) == 1
    assert records[0]["graph"] == "baseline"
