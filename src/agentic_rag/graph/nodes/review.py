"""Human approval interrupt before delivery."""
from langgraph.types import interrupt
from agentic_rag.graph.state import GraphState

def review_node(state: GraphState) -> GraphState:
    decision = interrupt({"kind": "review", "answer": state.get("answer", ""),
                          "documents": state.get("documents", [])})
    return {**state, "review_decision": str(decision)}
