"""General conversation and out-of-scope handling."""

from agentic_rag.graph.state import GraphState


def chat_node(state: GraphState) -> dict:
    return {
        "answer": "Chat responses are not connected yet.",
        "trace": ["chat: stub response"],
    }
