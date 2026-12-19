"""Pipeline 6 integration: pauses, resumes, and multi-turn tutoring memory."""

import gc

import pytest
from fakes import make_chunk
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from agentic_rag.config import settings
from agentic_rag.graph import builder
from agentic_rag.graph.checkpoint import get_pending, graph_config
from agentic_rag.graph.schemas import DocGrade, RouterResult
from agentic_rag.graph.state import new_turn_input


def _router_result(help_mode="explain", is_follow_up=False, route="retrieve"):
    return RouterResult(
        route=route,
        help_mode=help_mode,
        complexity="simple",
        is_follow_up=is_follow_up,
        confidence=0.95,
        reason="scripted pipeline 6 case",
    )


def _passing_answer_grade(_state):
    return {
        "answer_grade": {
            "passed": True,
            "score": 1.0,
            "grounded": True,
            "answers_question": True,
            "leak": None,
            "compiles": None,
            "reason": "",
        },
        "low_confidence": False,
        "trace": ["grade_answer: passed (test)"],
    }


def _script_tutoring_turn(fake_llm, help_mode, answer, is_follow_up=False):
    fake_llm.set(
        [
            _router_result(help_mode=help_mode, is_follow_up=is_follow_up),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content=answer),
        ]
    )


@pytest.fixture
def pipeline6_graph(monkeypatch, fake_retriever):
    monkeypatch.setattr(builder, "grade_answer_node", _passing_answer_grade)
    fake_retriever.set([make_chunk("A relevant C++ data structures passage.")])
    return builder.build_graph(checkpointer=MemorySaver())


@pytest.fixture
def sqlite_checkpoint_path(tmp_path):
    original_path = settings.checkpoint_path
    checkpoint_path = tmp_path / "pipeline6.sqlite"
    object.__setattr__(settings, "checkpoint_path", str(checkpoint_path))
    yield checkpoint_path
    object.__setattr__(settings, "checkpoint_path", original_path)


@pytest.fixture
def sqlite_checkpointers():
    checkpointers = []
    yield checkpointers
    for checkpointer in checkpointers:
        checkpointer.conn.close()


def test_full_solution_request_pauses_at_solution_gate(
    pipeline6_graph,
    fake_llm,
    fake_retriever,
):
    question = "Give me the full solution to two sum."
    thread_id = "pipeline6-solution-gate"
    fake_llm.set(
        [
            _router_result(help_mode="full_solution"),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="A complete solution. [1]"),
        ]
    )

    pipeline6_graph.invoke(new_turn_input(question), graph_config(thread_id))

    assert get_pending(pipeline6_graph, thread_id) == {
        "kind": "solution_gate",
        "problem": question,
        "hint_level": 0,
    }
    assert fake_retriever.calls == []
    assert len(fake_llm.calls) == 1

    pipeline6_graph.invoke(Command(resume={"choice": "full"}), graph_config(thread_id))

    pending = get_pending(pipeline6_graph, thread_id)
    assert pending is not None
    assert pending["kind"] == "review"
    assert pending["help_mode"] == "full_solution"
    assert pending["answer"] == "A complete solution. [1]"
    assert len(fake_retriever.calls) == 1

    completed = pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert get_pending(pipeline6_graph, thread_id) is None
    assert completed["answer"] == "A complete solution. [1]"
    assert completed["review_decision"] == "approve"
    assert completed["trace"][-1] == "deliver: sent"


def test_solution_gate_hint_choice_delivers_hint_and_advances_ladder(
    pipeline6_graph,
    fake_llm,
):
    thread_id = "pipeline6-solution-gate-hint"
    fake_llm.set(
        [
            _router_result(help_mode="full_solution"),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="Try considering the smallest useful state."),
        ]
    )

    pipeline6_graph.invoke(
        new_turn_input("Give me the full solution to two sum."),
        graph_config(thread_id),
    )
    pipeline6_graph.invoke(Command(resume={"choice": "hint"}), graph_config(thread_id))

    pending = get_pending(pipeline6_graph, thread_id)
    assert pending is not None
    assert pending["kind"] == "review"
    assert pending["help_mode"] == "hint"
    assert pending["answer"] == "Try considering the smallest useful state."

    completed = pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert completed["hint_level"] == 1
    assert completed["trace"][-1] == "deliver: sent (hint level now 1)"
    assert get_pending(pipeline6_graph, thread_id) is None


def test_vague_debug_question_pauses_for_clarification(pipeline6_graph, fake_llm):
    question = "My C++ code does not work."
    thread_id = "pipeline6-clarification"
    code = "int main() {\n    return 0\n}"
    fake_llm.set(
        [
            _router_result(help_mode="debug", route="clarify"),
            AIMessage(content="What error message do you see?"),
            _router_result(help_mode="debug"),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="The bug is in the return statement."),
        ]
    )

    pipeline6_graph.invoke(new_turn_input(question), graph_config(thread_id))

    assert get_pending(pipeline6_graph, thread_id) == {
        "kind": "clarification",
        "question": question,
        "clarifying_question": "What error message do you see?",
    }
    assert len(fake_llm.calls) == 2

    clarification = (
        f"Here is my code:\n```cpp\n{code}\n```\n"
        "The compiler says expected ';'."
    )
    pipeline6_graph.invoke(
        Command(resume={"clarification": clarification}),
        graph_config(thread_id),
    )

    pending = get_pending(pipeline6_graph, thread_id)
    state = pipeline6_graph.get_state(graph_config(thread_id)).values
    assert pending is not None
    assert pending["kind"] == "review"
    assert pending["help_mode"] == "debug"
    assert state["route"] == "retrieve"
    assert state["student_code"] == code
    assert code in fake_llm.calls[-1]
    assert "The compiler says expected ';'." in fake_llm.calls[-1]


def test_ta_revise_rewrites_and_generates_again_before_review(
    pipeline6_graph,
    fake_llm,
):
    thread_id = "pipeline6-ta-revise"
    feedback = "Explain why the loop invariant holds."
    fake_llm.set(
        [
            _router_result(),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="First explanation. [1]"),
            AIMessage(content="two sum invariant"),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="Revised explanation. [1]"),
        ]
    )

    pipeline6_graph.invoke(
        new_turn_input("Explain the two-sum algorithm."),
        graph_config(thread_id),
    )
    first_review = get_pending(pipeline6_graph, thread_id)
    assert first_review is not None
    assert first_review["kind"] == "review"
    assert first_review["retry_count"] == 0

    pipeline6_graph.invoke(
        Command(resume={"action": "revise", "feedback": feedback}),
        graph_config(thread_id),
    )

    second_review = get_pending(pipeline6_graph, thread_id)
    assert second_review is not None
    assert second_review["kind"] == "review"
    assert second_review["answer"] == "Revised explanation. [1]"
    assert second_review["retry_count"] == 1
    assert "rewrite #1" in "\n".join(pipeline6_graph.get_state(graph_config(thread_id)).values["trace"])
    assert feedback in fake_llm.calls[-3]
    assert f"Your previous attempt was rejected because: {feedback}." in fake_llm.calls[-1]
    assert fake_llm.responses == []


def test_approved_hint_starts_the_ladder_at_level_one(pipeline6_graph, fake_llm):
    thread_id = "pipeline6-hint-ladder"
    question = "Give me a hint for two sum."
    _script_tutoring_turn(fake_llm, "hint", "Consider a map of values to indices.")

    pipeline6_graph.invoke(new_turn_input(question), graph_config(thread_id))

    pending = get_pending(pipeline6_graph, thread_id)
    assert pending is not None
    assert pending["kind"] == "review"
    assert pending["help_mode"] == "hint"

    result = pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert result["hint_level"] == 1
    assert result["current_problem"] == question

    _script_tutoring_turn(fake_llm, "hint", "Think about what should be stored.", True)
    pipeline6_graph.invoke(new_turn_input("another hint"), graph_config(thread_id))

    second_review = get_pending(pipeline6_graph, thread_id)
    assert second_review is not None
    assert second_review["help_mode"] == "hint"
    assert "current hint level is 1" in fake_llm.calls[-1].lower()
    result = pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert result["hint_level"] == 2
    assert result["current_problem"] == question

    _script_tutoring_turn(fake_llm, "hint", "Try reasoning about complement values.", True)
    pipeline6_graph.invoke(new_turn_input("another hint"), graph_config(thread_id))

    third_review = get_pending(pipeline6_graph, thread_id)
    assert third_review is not None
    assert third_review["help_mode"] == "hint"
    assert "current hint level is 2" in fake_llm.calls[-1].lower()
    result = pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert result["hint_level"] == 3
    assert result["current_problem"] == question

    _script_tutoring_turn(fake_llm, "hint", "The complete solution follows.", True)
    pipeline6_graph.invoke(new_turn_input("another hint"), graph_config(thread_id))

    final_review = get_pending(pipeline6_graph, thread_id)
    final_state = pipeline6_graph.get_state(graph_config(thread_id)).values
    assert final_review is not None
    assert final_review["kind"] == "review"
    assert final_review["help_mode"] == "full_solution"
    assert final_state["hint_level"] == 3
    assert final_state["current_problem"] == question
    assert any("hints exhausted" in line for line in final_state["trace"])


def test_new_problem_resets_hint_ladder_after_two_hints(pipeline6_graph, fake_llm):
    thread_id = "pipeline6-new-problem"
    original_problem = "Give me a hint for two sum."

    _script_tutoring_turn(fake_llm, "hint", "Consider a map.")
    pipeline6_graph.invoke(new_turn_input(original_problem), graph_config(thread_id))
    pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    _script_tutoring_turn(fake_llm, "hint", "Think about complements.", True)
    pipeline6_graph.invoke(new_turn_input("another hint"), graph_config(thread_id))
    pipeline6_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )
    assert pipeline6_graph.get_state(graph_config(thread_id)).values["hint_level"] == 2

    new_problem = "Give me a hint for binary search."
    _script_tutoring_turn(fake_llm, "hint", "Check the middle element.")
    pipeline6_graph.invoke(new_turn_input(new_problem), graph_config(thread_id))

    pending = get_pending(pipeline6_graph, thread_id)
    state = pipeline6_graph.get_state(graph_config(thread_id)).values
    assert pending is not None
    assert pending["kind"] == "review"
    assert pending["help_mode"] == "hint"
    assert state["current_problem"] == new_problem
    assert state["hint_level"] == 0
    assert "current hint level is 0" in fake_llm.calls[-1].lower()


def test_review_pause_is_written_to_sqlite_checkpoint(
    monkeypatch,
    fake_llm,
    fake_retriever,
    sqlite_checkpoint_path,
    sqlite_checkpointers,
):
    monkeypatch.setattr(builder, "grade_answer_node", _passing_answer_grade)
    fake_retriever.set([make_chunk("A relevant C++ data structures passage.")])
    graph = builder.build_graph()
    sqlite_checkpointers.append(graph.checkpointer)
    thread_id = "pipeline6-sqlite"
    fake_llm.set(
        [
            _router_result(),
            DocGrade(relevant=True, score=1.0, reason="Relevant."),
            AIMessage(content="A grounded answer. [1]"),
        ]
    )

    graph.invoke(
        new_turn_input("Explain the data structure."),
        graph_config(thread_id),
    )

    pending_before_restart = get_pending(graph, thread_id)
    assert sqlite_checkpoint_path.exists()
    assert pending_before_restart is not None
    assert pending_before_restart["kind"] == "review"
    assert pending_before_restart["answer"] == "A grounded answer. [1]"

    first_checkpointer = graph.checkpointer
    first_checkpointer.conn.close()
    sqlite_checkpointers.remove(first_checkpointer)
    del graph
    gc.collect()

    restarted_graph = builder.build_graph()
    sqlite_checkpointers.append(restarted_graph.checkpointer)
    pending_after_restart = get_pending(restarted_graph, thread_id)

    assert pending_after_restart == pending_before_restart

    completed = restarted_graph.invoke(
        Command(resume={"action": "approve"}),
        graph_config(thread_id),
    )

    assert completed["answer"] == "A grounded answer. [1]"
    assert completed["review_decision"] == "approve"
    assert get_pending(restarted_graph, thread_id) is None
