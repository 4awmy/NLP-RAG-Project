from agentic_rag.graph.nodes.rewrite import rewrite_node

def test_rewrite_increments_retry_count():
    assert rewrite_node({"question": "q", "retry_count": 0})["retry_count"] == 1
