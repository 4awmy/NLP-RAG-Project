"""Intent and complexity routing node."""

from agentic_rag.graph.state import GraphState


def router_node(state: GraphState) -> dict:
    """Route to retrieval until the model-backed router is implemented."""
    return {
        "route": "retrieve",
        "route_confidence": 0.0,
        "help_mode": "explain",
        "complexity": "simple",
        "is_follow_up": False,
        "student_code": "",
        "trace": ["router: retrieve/explain (stub)"],
    }
