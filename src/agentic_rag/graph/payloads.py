"""Typed payloads sent to paused graph nodes and accepted when resuming."""

from typing import Literal

from typing_extensions import NotRequired, TypedDict

from agentic_rag.graph.state import CodeCheck, GateChoice, HelpMode, ReviewAction, SourceRef


class ClarificationPayload(TypedDict):
    kind: Literal["clarification"]
    question: str
    clarifying_question: str


class SolutionGatePayload(TypedDict):
    kind: Literal["solution_gate"]
    problem: str
    hint_level: int


class ReviewPayload(TypedDict):
    kind: Literal["review"]
    answer: str
    sources: list[SourceRef]
    help_mode: HelpMode
    code_check: CodeCheck
    low_confidence: bool
    retry_count: int


PausePayload = ClarificationPayload | SolutionGatePayload | ReviewPayload


class ClarificationResume(TypedDict):
    clarification: str


class GateResume(TypedDict):
    choice: GateChoice


class ReviewResume(TypedDict):
    action: ReviewAction
    edited_answer: NotRequired[str]
    feedback: NotRequired[str]
