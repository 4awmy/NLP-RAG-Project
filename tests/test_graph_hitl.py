"""Integration tests for checkpointer-backed interrupt/resume behavior."""

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from agentic_rag.graph.nodes.clarify import ask_user_node, make_clarifying_question_node
from agentic_rag.graph.state import GraphState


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
