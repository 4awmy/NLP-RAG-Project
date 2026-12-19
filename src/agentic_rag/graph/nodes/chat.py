"""Friendly chat and template-based out-of-scope refusal."""

from agentic_rag import llm
from agentic_rag.graph.prompts.chat import CHAT_PROMPT, OUT_OF_SCOPE_MESSAGE
from agentic_rag.graph.state import GraphState


def chat_node(state: GraphState) -> dict:
    if state.get("route") == "out_of_scope":
        return {
            "answer": OUT_OF_SCOPE_MESSAGE,
            "trace": ["chat: refused (out of scope)"],
        }

    if state.get("route") != "chat":
        raise ValueError("chat node requires route='chat' or route='out_of_scope'")

    response = llm.get_llm("generator").invoke(
        CHAT_PROMPT.format(question=state["question"])
    )
    if not isinstance(response.content, str):
        raise TypeError("Chat model returned non-text content.")
    answer = response.content.strip()
    if not answer:
        raise ValueError("Chat model returned an empty response.")
    return {
        "answer": answer,
        "trace": ["chat: small talk"],
    }
