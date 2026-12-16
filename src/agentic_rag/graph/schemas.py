"""Structured outputs used by routing and quality graders."""

from pydantic import BaseModel, Field

from agentic_rag.graph.state import Complexity, HelpMode, Route


class RouterResult(BaseModel):
    route: Route
    help_mode: HelpMode = Field(description="Ignored unless route == 'retrieve'.")
    complexity: Complexity
    is_follow_up: bool = Field(
        description="True if this continues current_problem (e.g. 'another hint')."
    )
    confidence: float = Field(ge=0, le=1)
    reason: str = Field(max_length=300)


class DocGrade(BaseModel):
    relevant: bool
    score: float = Field(ge=0, le=1)
    reason: str = Field(max_length=200)


class AnswerGrade(BaseModel):
    grounded: bool = Field(description="Every claim is supported by the numbered documents.")
    answers_question: bool
    leak: bool | None = Field(default=None, description="Hint mode only: gives away the solution.")
    score: float = Field(ge=0, le=1)
    reason: str = Field(max_length=300)


class JudgeResult(BaseModel):
    faithful: bool
    relevant: bool
    correct: bool
    hint_useful: bool | None = None
    hint_leaks: bool | None = None
    reason: str = Field(max_length=400)
