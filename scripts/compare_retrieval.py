"""Compare similarity and MMR retrieval on ten smoke questions."""

import re
from pathlib import Path

from agentic_rag.retrieval.store import get_retriever


QUESTIONS = [
    "Explain binary search",
    "How does a stack work?",
    "Difference between DFS and BFS",
    "Find two numbers that sum to a target",
    "Detect a cycle in a linked list",
    "Dynamic programming for climbing stairs",
    "Reverse a linked list",
    "Debug an off-by-one loop",
    "Heap operations",
    "Graph shortest paths",
]


def title(document) -> str:
    return document.metadata.get("title") or document.metadata.get("source") or "(untitled)"


def overlap(document, question: str) -> int:
    terms = set(re.findall(r"[a-zA-Z]+", question.lower()))
    text = f"{title(document)} {document.page_content}".lower()
    return sum(term in text for term in terms)


def main() -> None:
    lines = ["# Similarity vs MMR retrieval comparison", ""]
    wins = {"similarity": 0, "mmr": 0, "tie": 0}
    for question in QUESTIONS:
        scores = {}
        titles = {}
        for mode in ("similarity", "mmr"):
            documents = get_retriever(k=4, search_type=mode).invoke(question)
            titles[mode] = [title(document) for document in documents]
            scores[mode] = sum(overlap(document, question) for document in documents)
        if scores["similarity"] > scores["mmr"]:
            wins["similarity"] += 1
        elif scores["mmr"] > scores["similarity"]:
            wins["mmr"] += 1
        else:
            wins["tie"] += 1
        lines.extend(
            [
                f"## {question}",
                f"- Similarity ({scores['similarity']}): {', '.join(titles['similarity']) or '(none)'}",
                f"- MMR ({scores['mmr']}): {', '.join(titles['mmr']) or '(none)'}",
                "",
            ]
        )
    lines.extend(
        [
            "## Summary",
            f"- Similarity wins: {wins['similarity']}",
            f"- MMR wins: {wins['mmr']}",
            f"- Ties: {wins['tie']}",
        ]
    )
    output = Path("docs/results/retrieval_comparison.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
