"""Integration tests for checkpointer-backed interrupt/resume behavior."""

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from agentic_rag.graph.nodes.clarify import ask_user_node, make_clarifying_question_node
from agentic_rag.graph.nodes.solution_gate import solution_gate_node
from agentic_rag.graph.state import GraphState


def _single_node_graph(name, node):
    builder = StateGraph(GraphState)
    builder.add_node(name, node)
    builder.add_edge(START, name)
    builder.add_edge(name, END)
    return builder.compile(checkpointer=MemorySaver())


def test_clarification_pause_resumes_without_recalling_question_llm(fake_llm):
    fake_llm.set([AIMessage(content="What error message does the compiler show?")])
    clarification = "It says: expected ';' before return."
    graph_builder = StateGraph(GraphState)
    graph_builder.add_node("make_clarifying_question", make_clarifying_question_node)
    graph_builder.add_node("ask_user", ask_user_node)
    graph_builder.add_edge(START, "make_clarifying_question")
    graph_builder.add_edge("make_clarifying_question", "ask_user")
    graph_builder.add_edge("ask_user", END)
    graph = graph_builder.compile(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": "clarification-test"}}

    pending = graph.invoke({"question": "My C++ code does not work."}, config)

    assert len(fake_llm.calls) == 1
    assert "My C++ code does not work." in fake_llm.calls[0]
    assert "clarification" not in pending
    pause = graph.get_state(config).tasks[0].interrupts[0].value
    assert pause == {
        "kind": "clarification",
        "question": "My C++ code does not work.",
        "clarifying_question": "What error message does the compiler show?",
    }

    resumed = graph.invoke(
        Command(resume={"clarification": clarification}),
        config,
    )

    assert len(fake_llm.calls) == 1
    assert resumed["clarification"] == clarification
    assert resumed["question"] == f"My C++ code does not work.\n\n{clarification}"
    assert resumed["trace"][-1] == f"clarify: user replied ({len(clarification)} chars)"


@pytest.mark.parametrize(
    ("resume", "expected_mode", "expected_trace"),
    [
        (
            {"choice": "full"},
            "full_solution",
            "solution_gate: full solution confirmed",
        ),
        ({"choice": "hint"}, "hint", "solution_gate: hint selected"),
        ({"choice": "unknown"}, "hint", "solution_gate: defaulted to a hint"),
    ],
)
def test_solution_gate_pause_resumes_safely(
    fake_llm,
    resume,
    expected_mode,
    expected_trace,
):
    graph = _single_node_graph("solution_gate", solution_gate_node)
    config = {"configurable": {"thread_id": "solution-gate-test"}}
    initial = {
        "question": "Can you solve this problem?",
        "current_problem": "Find the shortest path.",
        "hint_level": 0,
        "help_mode": "full_solution",
    }

    pending = graph.invoke(initial, config)

    assert fake_llm.calls == []
    assert pending["help_mode"] == "full_solution"
    pause = graph.get_state(config).tasks[0].interrupts[0].value
    assert pause == {
        "kind": "solution_gate",
        "problem": "Find the shortest path.",
        "hint_level": 0,
    }

    resumed = graph.invoke(Command(resume=resume), config)

    assert resumed["help_mode"] == expected_mode
    assert resumed["trace"][-1] == expected_trace
