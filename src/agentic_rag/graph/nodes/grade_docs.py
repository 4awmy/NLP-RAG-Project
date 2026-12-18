"""Retrieval evaluator integration point."""

from agentic_rag.graph.state import GraphState


def grade_docs_node(state: GraphState) -> dict:
    documents = state.get("documents", [])
    return {
        "doc_grade": {
            "passed": False,
            "score": 0.0,
            "relevant": 0,
            "total": len(documents),
            "reason": "Document grading is not connected yet.",
        },
        "low_confidence": True,
        "trace": [f"grade_docs: 0/{len(documents)} relevant (stub)"],
    }
