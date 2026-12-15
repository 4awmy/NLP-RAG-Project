"""Query refinement integration point."""
from agentic_rag.graph.state import GraphState

def rewrite_node(state: GraphState) -> GraphState:
    # TODO: preserve the original question and store a separate search query.
    return {**state, "retry_count": state.get("retry_count", 0) + 1}
