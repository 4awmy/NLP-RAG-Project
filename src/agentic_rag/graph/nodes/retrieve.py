"""Retrieve evidence for the current question."""

from agentic_rag.graph.state import GraphState


def retrieve_node(state: GraphState) -> dict:
    query = state.get("search_query") or state["question"]
    return {
        "documents": [],
        "trace": [f'retrieve: 0 docs for "{query[:60]}" (stub)'],
    }
