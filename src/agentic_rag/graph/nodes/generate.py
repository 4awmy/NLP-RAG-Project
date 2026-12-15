"""Grounded answer generation integration point."""
from agentic_rag.graph.state import GraphState

def generate_node(state: GraphState) -> GraphState:
    return {**state, "answer": "Connect a grounded generation chain before use."}
