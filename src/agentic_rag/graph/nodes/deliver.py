"""Final answer delivery integration point."""

from agentic_rag.graph.state import GraphState


def deliver_node(state: GraphState) -> dict:
    return {"trace": ["deliver: sent (stub)"]}
