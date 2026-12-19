"""Typed run records for evaluation."""

from typing import Literal, TypedDict

from agentic_rag.graph.state import (
    AnswerGradeDict,
    CodeCheck,
    EvalSplit,
    HelpMode,
    PauseKind,
    Route,
    SourceRef,
)


class RunRecord(TypedDict):
    run_id: str
    graph: Literal["agentic", "baseline"]
    row_id: str
    question: str
    split: EvalSplit | None
    turn: int
    route: Route | None
    help_mode: HelpMode | None
    hint_level: int
    retry_count: int
    pauses_hit: list[PauseKind]
    trace: list[str]
    retrieved: list[dict]
    answer: str
    sources: list[SourceRef]
    code_check: CodeCheck | dict
    answer_grade: AnswerGradeDict | dict
    low_confidence: bool
    latency_ms: float
    node_latency_ms: dict[str, float]
    tokens: dict[str, int]
    error: str
