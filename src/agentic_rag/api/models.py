"""Request and response models for the HTTP API."""

from typing import Any

from pydantic import BaseModel, Field


class CreateThreadResponse(BaseModel):
    thread_id: str


class MessageRequest(BaseModel):
    question: str = Field(min_length=1, max_length=8000)


class ResumeRequest(BaseModel):
    value: dict[str, Any]


class StateSummary(BaseModel):
    route: str | None
    route_confidence: float
    help_mode: str | None
    hint_level: int
    retry_count: int
    max_retries: int
    max_hint_level: int
    low_confidence: bool
    code_check: dict[str, Any]


class StateResponse(BaseModel):
    summary: StateSummary
    next: list[str]
    pending: dict[str, Any] | None
    trace: list[str]


class HealthResponse(BaseModel):
    ok: bool
    index_loaded: bool
    fake_mode: bool


class DocumentOut(BaseModel):
    chunk_id: str
    title: str
    heading: str
    source_id: str
    doc_type: str
    section: str
    snippet: str
