"""Conditional routing functions for the graph."""
from agentic_rag.graph.state import GraphState

def route_after_router(state: GraphState) -> str:
    return state.get("route", "retrieve")

def route_after_docs(state: GraphState) -> str:
    if state.get("error"):
        return "retry" if state.get("retry_count", 0) < 2 else "insufficient"
    return "generate"

def route_after_review(state: GraphState) -> str:
    return "deliver" if state.get("review_decision") == "approve" else "revise"
