from agentic_rag.evaluation import run_eval


def test_run_eval_parser_accepts_contract_options(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        [
            "agentic-rag-eval",
            "run",
            "--graph",
            "baseline",
            "--dataset",
            "data/eval/qa.jsonl",
            "--split",
            "held_out",
            "--limit",
            "2",
        ],
    )
    monkeypatch.setattr(run_eval, "run", lambda *args: "run-123")

    run_eval.main()
    assert capsys.readouterr().out.strip() == "run-123"
