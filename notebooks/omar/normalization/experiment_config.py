# notebooks/omar/normalization/experiment_config.py
"""Paths and settings for the normalization experiments (stage 2.2 lab)."""
from pathlib import Path

# This file lives in notebooks/omar/normalization/, so the repo root is three folders up.
LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]

SAMPLE_DIR = LAB_DIR / "data" / "sample"
QUERIES_FILE = SAMPLE_DIR / "queries.json"
RESULTS_DIR = LAB_DIR / "results"

# Named normalization levels, from no change to most aggressive (built in file 04).
NORMALIZATION_LEVELS = ["raw", "clean", "clean_nfkc", "lower", "aggressive_stem", "aggressive_lemma"]

# How many results we look at when scoring retrieval (Recall@k).
TOP_K_VALUES = [1, 3, 5]

# Small, fast sentence-embedding model for the dense-retrieval experiment (file 05).
DENSE_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def describe_settings() -> None:
    """Print every path (relative to the repo root) and whether it exists yet."""
    for name, path in [("LAB_DIR", LAB_DIR), ("SAMPLE_DIR", SAMPLE_DIR),
                       ("QUERIES_FILE", QUERIES_FILE), ("RESULTS_DIR", RESULTS_DIR)]:
        relative_path = path.relative_to(REPO_ROOT).as_posix()
        print(f"{name:<13} {relative_path:<54} exists={path.exists()}")
    print(f"{'LEVELS':<13} {NORMALIZATION_LEVELS}")


if __name__ == "__main__":
    describe_settings()