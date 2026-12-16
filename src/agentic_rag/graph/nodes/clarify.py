"""Clarification question and answer stubs."""

from agentic_rag.graph.state import GraphState


def make_clarifying_question_node(state: GraphState) -> dict:
    return {
        "clarifying_question": "Could you share more details about your question?",
        "trace": ['clarify: asked "Could you share more details?"'],
    }


def ask_user_node(state: GraphState) -> dict:
    return {
        "clarification": "",
        "trace": ["clarify: awaiting user response (stub)"],
    }
