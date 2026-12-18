"""Faithfulness and groundedness evaluator integration point."""

from agentic_rag.graph.state import GraphState


def grade_answer_node(state: GraphState) -> dict:
    return {
        "answer_grade": {
            "passed": False,
            "score": 0.0,
            "grounded": False,
            "answers_question": False,
            "leak": None,
            "compiles": None,
            "reason": "Answer grading is not connected yet.",
        },
        "low_confidence": True,
        "trace": ["grade_answer: not graded (stub)"],
    }
