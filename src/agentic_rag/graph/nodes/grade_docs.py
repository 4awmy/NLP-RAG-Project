"""Retrieval evaluator integration point."""
from agentic_rag.graph.state import GraphState

def grade_docs_node(state: GraphState) -> GraphState:
    # TODO: score relevance and store grade fields for conditional routing.
    return {**state, "retry_count": state.get("retry_count", 0)}
