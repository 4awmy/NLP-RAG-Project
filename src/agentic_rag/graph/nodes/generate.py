"""Grounded answer generation integration point."""

from agentic_rag.graph.state import GraphState


def generate_node(state: GraphState) -> dict:
    return {
        "answer": "Answer generation is not connected yet.",
        "sources": [],
        "trace": ["generate: stub answer (0 sources)"],
    }
