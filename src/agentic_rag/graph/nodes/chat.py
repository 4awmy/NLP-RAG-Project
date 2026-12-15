"""General conversation and out-of-scope handling."""
from agentic_rag.graph.state import GraphState

def chat_node(state: GraphState) -> GraphState:
    return {**state, "answer": "Connect the chat model and scope policy to enable this branch."}
