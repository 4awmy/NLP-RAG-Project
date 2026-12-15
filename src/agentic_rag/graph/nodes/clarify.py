"""Ambiguity check and clarification interrupt integration point."""
from langgraph.types import interrupt
from agentic_rag.graph.state import GraphState

def clarify_node(state: GraphState) -> GraphState:
    response = interrupt({"kind": "clarification", "question": state["question"]})
    return {**state, "clarification": str(response)}
