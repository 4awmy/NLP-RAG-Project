"""Query refinement integration point."""

from agentic_rag.graph.state import GraphState


def rewrite_node(state: GraphState) -> dict:
    retry_count = state.get("retry_count", 0) + 1
    query = state.get("search_query") or state["question"]
    return {
        "search_query": query,
        "retry_count": retry_count,
        "trace": [f'rewrite #{retry_count}: "{query[:60]}" (stub)'],
    }
