"""Check that held-out evaluation problems are not in the built knowledge index."""

from pathlib import Path


def main() -> int:
    index_dir = Path("data/index")
    meta_path = index_dir / "index_meta.json"
    heldout_dir = Path("data/eval/heldout")
    violations = []

    if heldout_dir.exists():
        for problem in heldout_dir.glob("*.md"):
            problem_id = problem.stem
            if meta_path.is_file():
                metadata = meta_path.read_text(encoding="utf-8")
                if problem_id in metadata or str(problem) in metadata:
                    violations.append(f"held-out path/id appears in index metadata: {problem}")

    if violations:
        print("\n".join(violations))
        return 1

    print("Held-out leakage metadata check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
