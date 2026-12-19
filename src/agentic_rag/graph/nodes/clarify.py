"""Generate clarification questions and pause for the student's response."""

from collections.abc import Mapping

from langgraph.types import interrupt

from agentic_rag import llm
from agentic_rag.graph.payloads import ClarificationPayload
from agentic_rag.graph.prompts.clarify import CLARIFY_PROMPT
from agentic_rag.graph.state import GraphState


def make_clarifying_question_node(state: GraphState) -> dict:
    response = llm.get_llm("generator").invoke(
        CLARIFY_PROMPT.format(question=state["question"])
    )
    if not isinstance(response.content, str):
        raise TypeError("Clarification model returned non-text content.")
    clarifying_question = response.content.strip()
    if not clarifying_question:
        raise ValueError("Clarification model returned an empty question.")
    return {
        "clarifying_question": clarifying_question,
        "trace": [f"clarify: question generated ({len(clarifying_question)} chars)"],
    }


def ask_user_node(state: GraphState) -> dict:
    payload: ClarificationPayload = {
        "kind": "clarification",
        "question": state["question"],
        "clarifying_question": state["clarifying_question"],
    }
    response = interrupt(payload)
    if not isinstance(response, Mapping):
        raise TypeError("Clarification resume value must be a mapping.")
    clarification = response.get("clarification")
    if not isinstance(clarification, str):
        raise TypeError("Clarification resume value must contain a string 'clarification'.")
    clarification = clarification.strip()
    if not clarification:
        raise ValueError("Clarification response cannot be empty.")
    return {
        "clarification": clarification,
        "question": f"{state['question']}\n\n{clarification}",
        "trace": [f"clarify: user replied ({len(clarification)} chars)"],
    }
