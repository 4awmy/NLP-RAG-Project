"""Student choice before a requested full solution."""

from agentic_rag.graph.state import GraphState


def solution_gate_node(state: GraphState) -> dict:
    return {
        "help_mode": "hint",
        "trace": ["solution_gate: defaulted to a hint (stub)"],
    }
