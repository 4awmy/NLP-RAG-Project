"""Retrieve evidence for the current question."""
from agentic_rag.graph.state import GraphState
from agentic_rag.retrieval.store import get_retriever

def retrieve_node(state: GraphState) -> GraphState:
    docs = get_retriever().invoke(state["question"])
    return {**state, "documents": docs}
