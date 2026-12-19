"""Evaluation runner entry point."""

import argparse

from agentic_rag.evaluation.harness import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Run QA and path-level evaluation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="run a graph over a dataset")
    run_parser.add_argument("--graph", choices=["agentic", "baseline"], default="agentic")
    run_parser.add_argument("--dataset", default="data/eval/qa.jsonl")
    run_parser.add_argument("--split", choices=["in_corpus", "held_out"])
    run_parser.add_argument("--limit", type=int)

    args = parser.parse_args()
    if args.command == "run":
        run_id = run(args.graph, args.dataset, args.split, args.limit)
        print(run_id)


if __name__ == "__main__":
    main()
