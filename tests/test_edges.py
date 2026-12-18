from agentic_rag.graph.edges import route_after_router, route_after_review
from agentic_rag.graph.names import REWRITE, RETRIEVE

def test_router_branch_defaults_to_retrieval():
    assert route_after_router({"question": "q"}) == RETRIEVE

def test_review_requires_explicit_approval():
    assert route_after_review({"question": "q", "review_decision": "revise"}) == REWRITE
