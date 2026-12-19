"""Human review pause and resume handling."""

from collections.abc import Mapping

from langgraph.types import interrupt

from agentic_rag.graph.payloads import ReviewPayload
from agentic_rag.graph.state import CodeCheck, GraphState


DEFAULT_CODE_CHECK: CodeCheck = {
    "ran": False,
    "ok": None,
    "errors": "",
    "blocks": 0,
}


def _code_check(state: GraphState) -> CodeCheck:
    value = state.get("code_check")
    if not isinstance(value, Mapping):
        return DEFAULT_CODE_CHECK.copy()

    required = ("ran", "ok", "errors", "blocks")
    if not all(key in value for key in required):
        return DEFAULT_CODE_CHECK.copy()

    return {
        "ran": bool(value["ran"]),
        "ok": value["ok"] if value["ok"] is None or isinstance(value["ok"], bool) else None,
        "errors": str(value["errors"]),
        "blocks": int(value["blocks"]),
    }


def review_node(state: GraphState) -> dict:
    help_mode = state.get("help_mode")
    if help_mode not in ("explain", "hint", "full_solution", "debug"):
        help_mode = "explain"

    payload: ReviewPayload = {
        "kind": "review",
        "answer": state.get("answer", ""),
        "sources": state.get("sources", []),
        "help_mode": help_mode,
        "code_check": _code_check(state),
        "low_confidence": bool(state.get("low_confidence", False)),
        "retry_count": int(state.get("retry_count", 0)),
    }
    response = interrupt(payload)

    if not isinstance(response, Mapping):
        return {
            "review_decision": "revise",
            "reviewer_feedback": "invalid review input",
            "trace": ['review: revise "invalid review input"'],
        }

    action = response.get("action")
    if action == "approve":
        return {
            "review_decision": "approve",
            "trace": ["review: approved"],
        }

    if action == "edit":
        edited_answer = response.get("edited_answer")
        if isinstance(edited_answer, str) and edited_answer.strip():
            return {
                "review_decision": "edit",
                "answer": edited_answer,
                "trace": ["review: edited"],
            }

    if action == "revise":
        feedback = response.get("feedback")
        if isinstance(feedback, str) and feedback.strip():
            return {
                "review_decision": "revise",
                "reviewer_feedback": feedback.strip(),
                "trace": [f'review: revise "{feedback.strip()}"'],
            }

    return {
        "review_decision": "revise",
        "reviewer_feedback": "invalid review input",
        "trace": ['review: revise "invalid review input"'],
    }
