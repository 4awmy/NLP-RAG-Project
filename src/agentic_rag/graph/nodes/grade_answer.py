"""Faithfulness and groundedness evaluator integration point."""
from agentic_rag.graph.state import GraphState

def grade_answer_node(state: GraphState) -> GraphState:
    # TODO: grade answer against retrieved evidence and route on threshold.
    return state
