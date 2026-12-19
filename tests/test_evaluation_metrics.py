from agentic_rag.evaluation.metrics import (
    accuracy,
    context_precision,
    hit_at_k,
    macro_f1,
    mrr,
    percentile,
    recall_at_k,
    retry_distribution,
)


def test_exact_routing_metrics():
    assert accuracy(["chat", "retrieve", "clarify"], ["chat", "clarify", "clarify"]) == 2 / 3
    assert macro_f1(["chat", "retrieve"], ["chat", "chat"]) >= 0


def test_retrieval_metrics():
    assert hit_at_k(["a", "b"], ["b"], 2) == 1
    assert recall_at_k(["a", "b"], ["b", "c"], 2) == 0.5
    assert mrr(["a", "b"], ["b"]) == 0.5
    assert context_precision([{"doc_id": "b"}, {"doc_id": "c"}], ["b"]) == 0.5


def test_loop_and_latency_metrics():
    assert retry_distribution([{"retry_count": 0}, {"retry_count": 2}, {"retry_count": 0}]) == {
        0: 2,
        2: 1,
    }
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
