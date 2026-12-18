"""Human approval integration point."""

from agentic_rag.graph.state import GraphState


def review_node(state: GraphState) -> dict:
    return {
        "review_decision": "approve",
        "trace": ["review: auto-approved (stub)"],
    }
