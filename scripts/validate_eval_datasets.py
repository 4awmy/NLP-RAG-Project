"""Validate evaluation JSONL datasets without making API calls."""

import argparse
import json
from pathlib import Path


def validate(path: Path) -> list[str]:
    errors = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                errors.append(f"{path}:{line_number}: invalid JSON: {error}")
                continue
            if not isinstance(row, dict):
                errors.append(f"{path}:{line_number}: row must be an object")
            elif "question" not in row:
                errors.append(f"{path}:{line_number}: missing question")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    errors = []
    for path in args.paths:
        errors.extend(validate(path))
    if errors:
        print("\n".join(errors))
        return 1
    print("Evaluation datasets are valid JSONL.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
