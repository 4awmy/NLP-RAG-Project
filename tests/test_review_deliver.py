from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from agentic_rag.graph.edges import route_after_review
from agentic_rag.graph.names import DELIVER, REWRITE
from agentic_rag.graph.nodes.deliver import deliver_node
from agentic_rag.graph.nodes.review import review_node
from agentic_rag.graph.state import GraphState


def single_node_review_graph():
    builder = StateGraph(GraphState)
    builder.add_node("review", review_node)
    builder.add_edge(START, "review")
    builder.add_edge("review", END)
    return builder.compile(checkpointer=MemorySaver())


INITIAL = {
    "question": "How do pointers work?",
    "answer": "Use a pointer.",
    "sources": [],
    "help_mode": "explain",
    "code_check": {
        "ran": False,
        "ok": None,
        "errors": "",
        "blocks": 0,
    },
    "low_confidence": False,
    "retry_count": 0,
}


def test_review_pause_payload():
    graph = single_node_review_graph()
    config = {"configurable": {"thread_id": "review-payload"}}

    graph.invoke(INITIAL, config)
    payload = graph.get_state(config).tasks[0].interrupts[0].value

    assert payload["kind"] == "review"
    assert payload["answer"] == "Use a pointer."
    assert payload["help_mode"] == "explain"
    assert payload["code_check"]["blocks"] == 0


def test_review_approve():
    graph = single_node_review_graph()
    config = {"configurable": {"thread_id": "review-approve"}}
    graph.invoke(INITIAL, config)

    resumed = graph.invoke(Command(resume={"action": "approve"}), config)

    assert resumed["review_decision"] == "approve"
    assert resumed["trace"][-1] == "review: approved"
    assert route_after_review(resumed) == DELIVER


def test_review_edit():
    graph = single_node_review_graph()
    config = {"configurable": {"thread_id": "review-edit"}}
    graph.invoke(INITIAL, config)

    resumed = graph.invoke(
        Command(resume={"action": "edit", "edited_answer": "A pointer stores an address."}),
        config,
    )

    assert resumed["review_decision"] == "edit"
    assert resumed["answer"] == "A pointer stores an address."
    assert resumed["trace"][-1] == "review: edited"
    assert route_after_review(resumed) == DELIVER


def test_review_revise():
    graph = single_node_review_graph()
    config = {"configurable": {"thread_id": "review-revise"}}
    graph.invoke(INITIAL, config)

    resumed = graph.invoke(
        Command(resume={"action": "revise", "feedback": "add complexity"}),
        config,
    )

    assert resumed["review_decision"] == "revise"
    assert resumed["reviewer_feedback"] == "add complexity"
    assert resumed["trace"][-1] == 'review: revise "add complexity"'
    assert route_after_review(resumed) == REWRITE


def test_malformed_review_defaults_to_revise():
    graph = single_node_review_graph()
    config = {"configurable": {"thread_id": "review-invalid"}}
    graph.invoke(INITIAL, config)

    resumed = graph.invoke(Command(resume={"action": "edit"}), config)

    assert resumed["review_decision"] == "revise"
    assert resumed["reviewer_feedback"] == "invalid review input"
    assert resumed["trace"][-1] == 'review: revise "invalid review input"'


def test_deliver_increments_only_hints():
    hint = deliver_node(
        {"help_mode": "hint", "hint_level": 1, "answer": "Think about pointers."}
    )
    explain = deliver_node(
        {"help_mode": "explain", "hint_level": 7, "answer": "Pointers store addresses."}
    )

    assert hint["hint_level"] == 2
    assert hint["trace"] == ["deliver: sent (hint level now 2)"]
    assert "hint_level" not in explain
    assert explain["trace"] == ["deliver: sent"]
