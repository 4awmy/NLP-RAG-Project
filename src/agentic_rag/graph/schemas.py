"""Structured outputs used by routing and quality graders."""
from typing import Literal
from pydantic import BaseModel, Field

class RouterResult(BaseModel):
    route: Literal["chat", "clarify", "retrieve", "out_of_scope"]
    confidence: float = Field(ge=0, le=1)
    reason: str

class GradeResult(BaseModel):
    passed: bool
    score: float = Field(ge=0, le=1)
    reason: str
