"""Shared state passed between graph nodes."""
from typing import TypedDict, NotRequired, Any

class GraphState(TypedDict):
    question: str
    route: NotRequired[str]
    answer: NotRequired[str]
    documents: NotRequired[list[Any]]
    retry_count: NotRequired[int]
    clarification: NotRequired[str]
    review_decision: NotRequired[str]
    reviewer_feedback: NotRequired[str]
    error: NotRequired[str]
