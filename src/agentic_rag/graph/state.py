"""Shared state passed between graph nodes.

Nodes return partial updates, append exactly one trace line, and never copy the
entire state. ``current_problem`` and ``hint_level`` persist across turns.
"""

import copy
from typing import Annotated, Any, Literal

from typing_extensions import Required, TypedDict

from langchain_core.documents import Document

Route = Literal["chat", "clarify", "retrieve", "out_of_scope"]
HelpMode = Literal["explain", "hint", "full_solution", "debug"]
Complexity = Literal["simple", "complex"]
DocType = Literal["book", "explanation", "guideline", "problem"]
Section = Literal["statement", "hint_1", "hint_2", "hint_3", "solution", "explanation", "body"]
Difficulty = Literal["easy", "medium", "hard"]
PauseKind = Literal["clarification", "solution_gate", "review"]
ReviewAction = Literal["approve", "edit", "revise"]
GateChoice = Literal["hint", "full"]
LLMRole = Literal["router", "grader", "generator", "judge"]
EvalSplit = Literal["in_corpus", "held_out"]

TRACE_RESET = "__reset__"


def trace_reducer(old: list[str] | None, new: list[str]) -> list[str]:
    """Append trace lines, or start a fresh trace when explicitly requested."""
    if new and new[0] == TRACE_RESET:
        return list(new[1:])
    return (old or []) + list(new)


class DocGradeDict(TypedDict):
    passed: bool
    score: float
    relevant: int
    total: int
    reason: str


class AnswerGradeDict(TypedDict):
    passed: bool
    score: float
    grounded: bool
    answers_question: bool
    leak: bool | None
    compiles: bool | None
    reason: str


class CodeCheck(TypedDict):
    ran: bool
    ok: bool | None
    errors: str
    blocks: int


class SourceRef(TypedDict):
    n: int
    chunk_id: str
    title: str
    heading: str
    section: Section
    source_id: str
    doc_type: DocType
    page_start: int | None


class GraphState(TypedDict, total=False):
    # Input / clarification (per-turn)
    question: Required[str]
    clarification: str
    clarifying_question: str
    # Router output (per-turn)
    route: Route | None
    route_confidence: float
    help_mode: HelpMode | None
    complexity: Complexity | None
    is_follow_up: bool
    student_code: str
    # Tutoring memory (persistent across turns in a thread)
    current_problem: str
    hint_level: int
    # Retrieval loop (per-turn)
    search_query: str
    documents: list[Document]
    doc_grade: DocGradeDict | dict
    # Answer loop (per-turn)
    answer: str
    sources: list[SourceRef]
    code_check: CodeCheck | dict
    answer_grade: AnswerGradeDict | dict
    low_confidence: bool
    retry_count: int
    # Review (per-turn)
    review_decision: ReviewAction | None
    reviewer_feedback: str
    # Observability (per-turn)
    trace: Annotated[list[str], trace_reducer]
    error: str


PERSISTENT_FIELDS = frozenset({"current_problem", "hint_level"})

PER_TURN_DEFAULTS: dict[str, Any] = {
    "clarification": "",
    "clarifying_question": "",
    "route": None,
    "route_confidence": 0.0,
    "help_mode": None,
    "complexity": None,
    "is_follow_up": False,
    "student_code": "",
    "search_query": "",
    "documents": [],
    "doc_grade": {},
    "answer": "",
    "sources": [],
    "code_check": {},
    "answer_grade": {},
    "low_confidence": False,
    "retry_count": 0,
    "review_decision": None,
    "reviewer_feedback": "",
    "error": "",
}


def new_turn_input(question: str) -> dict[str, Any]:
    """Reset per-turn data without changing persistent tutoring memory."""
    return {
        "question": question,
        **copy.deepcopy(PER_TURN_DEFAULTS),
        "trace": [TRACE_RESET],
    }
