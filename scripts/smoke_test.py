"""Run a 12-question baseline smoke test and write a Markdown report."""

from pathlib import Path

from agentic_rag.graph.builder import build_baseline_graph


QUESTIONS = [
    ("Explain how a binary search works.", "explain"),
    ("Explain when a stack is better than an array.", "explain"),
    ("Explain the difference between DFS and BFS.", "explain"),
    ("Give me a hint for finding two numbers that sum to a target.", "hint"),
    ("Hint for traversing a linked list cycle.", "hint"),
    ("Give me the next hint for dynamic programming.", "hint"),
    ("Give the full C++17 solution for binary search.", "full_solution"),
    ("Show a complete solution for reversing a linked list.", "full_solution"),
    ("Debug this C++ loop: for (int i = 1; i <= n; i--) cout << i;", "debug"),
    ("Find the bug in my two-pointer partition code.", "debug"),
    ("Help.", "vague"),
    ("Write a Python function to sort a list.", "python"),
]


def title(document) -> str:
    return document.metadata.get("title") or document.metadata.get("source") or "(untitled)"


def main() -> None:
    graph = build_baseline_graph()
    rows = []
    failures = []
    for question, mode in QUESTIONS:
        result = graph.invoke({"question": question})
        answer = str(result.get("answer", ""))
        documents = result.get("documents", [])
        titles = ", ".join(dict.fromkeys(title(document) for document in documents)) or "(none)"
        lower_answer = answer.lower()
        if mode == "hint" and "```cpp" in lower_answer:
            failures.append(f"- **hint:** {question} — returned C++ code")
        if mode == "python" and "python" not in lower_answer and "c++" in lower_answer:
            failures.append(f"- **python:** {question} — reframed as C++")
        if mode == "vague" and len(answer) > 500:
            failures.append(f"- **vague:** {question} — speculative lengthy answer")
        rows.append(
            f"### {mode}: {question}\n\n**Retrieved titles:** {titles}\n\n"
            f"**Answer:**\n\n{answer}\n"
        )

    output = Path("docs/results/baseline_smoke.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "# Baseline RAG smoke test\n\n"
        + "\n\n".join(rows)
        + "\n\n## Recorded failures\n\n"
        + ("\n".join(failures) if failures else "- No heuristic failures detected.\n"),
        encoding="utf-8",
    )
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
