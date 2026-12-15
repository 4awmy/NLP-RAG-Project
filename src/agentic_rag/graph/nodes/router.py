"""Intent and complexity routing node."""
from agentic_rag.graph.state import GraphState

def router_node(state: GraphState) -> GraphState:
    # TODO: invoke get_llm().with_structured_output(RouterResult).
    return {**state, "route": "retrieve"}
