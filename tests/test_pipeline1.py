"""Pipeline 1 integration: config (1.1) + contract and stubs (1.2) + fakes (1.3).

The graph must run end to end without touching a model. Retriever calls are
isolated through the shared fake. A conversation thread must start every new
question with a fresh trace while keeping its tutoring memory.
"""
from langgraph.checkpoint.memory import MemorySaver

from agentic_rag.graph.builder import build_graph
from agentic_rag.graph.names import DELIVER, ROUTER
from agentic_rag.graph.state import new_turn_input


def test_stub_graph_runs_without_calling_a_model(fake_llm, fake_retriever):
    result = build_graph().invoke(new_turn_input("Explain binary search"))

    assert result["trace"][0].startswith(f"{ROUTER}:")
    assert result["trace"][-1].startswith(f"{DELIVER}:")
    assert fake_llm.calls == []
    assert fake_retriever.calls


def test_new_question_in_same_thread_starts_fresh_trace_and_keeps_memory(
    fake_llm,
    fake_retriever,
):
    graph = build_graph(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": "student-1"}}

    graph.invoke(new_turn_input("Give me a hint for two sum"), config)
    fake_retriever.calls.clear()
    graph.update_state(config, {"current_problem": "two sum", "hint_level": 1})
    second = graph.invoke(new_turn_input("Another hint please"), config)

    assert sum(line.startswith(f"{ROUTER}:") for line in second["trace"]) == 1
    assert second["current_problem"] == "two sum"
    assert second["hint_level"] == 1
    assert fake_retriever.calls
