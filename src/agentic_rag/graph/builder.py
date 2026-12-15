"""Graph construction entry point."""
from langgraph.graph import END, START, StateGraph
from agentic_rag.graph.state import GraphState
from agentic_rag.graph.nodes.router import router_node
from agentic_rag.graph.nodes.chat import chat_node
from agentic_rag.graph.nodes.clarify import clarify_node
from agentic_rag.graph.nodes.retrieve import retrieve_node
from agentic_rag.graph.nodes.grade_docs import grade_docs_node
from agentic_rag.graph.nodes.rewrite import rewrite_node
from agentic_rag.graph.nodes.generate import generate_node
from agentic_rag.graph.nodes.grade_answer import grade_answer_node
from agentic_rag.graph.nodes.review import review_node
from agentic_rag.graph.edges import route_after_router, route_after_docs, route_after_review

def build_graph(checkpointer=None):
    graph = StateGraph(GraphState)
    nodes = {"router": router_node, "chat": chat_node, "clarify": clarify_node,
             "retrieve": retrieve_node, "grade_docs": grade_docs_node, "rewrite": rewrite_node,
             "generate": generate_node, "grade_answer": grade_answer_node, "review": review_node}
    for name, node in nodes.items():
        graph.add_node(name, node)
    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", route_after_router,
                                {"chat": "chat", "out_of_scope": "chat", "clarify": "clarify", "retrieve": "retrieve"})
    graph.add_edge("chat", END)
    graph.add_edge("clarify", "router")
    graph.add_edge("retrieve", "grade_docs")
    graph.add_conditional_edges("grade_docs", route_after_docs,
                                {"retry": "rewrite", "insufficient": END, "generate": "generate"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("generate", "grade_answer")
    graph.add_edge("grade_answer", "review")
    graph.add_conditional_edges("review", route_after_review,
                                {"deliver": END, "revise": "rewrite"})
    return graph.compile(checkpointer=checkpointer)
