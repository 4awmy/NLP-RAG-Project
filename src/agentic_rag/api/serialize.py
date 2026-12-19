"""JSON-safe conversion for graph updates and pause payloads."""

import math
from collections.abc import Mapping
from typing import Any

from langchain_core.documents import Document
from pydantic import BaseModel

from agentic_rag.api.models import DocumentOut

_DROP = object()


def _document_out(document: Document) -> dict[str, str]:
    metadata = document.metadata or {}
    display_text = metadata.get("display_text") or document.page_content
    return DocumentOut(
        chunk_id=str(metadata.get("chunk_id") or ""),
        title=str(metadata.get("title") or ""),
        heading=str(metadata.get("heading") or ""),
        source_id=str(metadata.get("source_id") or ""),
        doc_type=str(metadata.get("doc_type") or ""),
        section=str(metadata.get("section") or ""),
        snippet=str(display_text)[:300],
    ).model_dump()


def _convert(value: Any) -> Any:
    if isinstance(value, Document):
        return _document_out(value)
    if isinstance(value, BaseModel):
        return _convert(value.model_dump())
    if isinstance(value, Mapping):
        converted = {}
        for key, item in value.items():
            if not isinstance(key, str):
                continue
            safe_item = _convert(item)
            if safe_item is not _DROP:
                converted[key] = safe_item
        return converted
    if isinstance(value, (list, tuple)):
        return [safe_item for item in value if (safe_item := _convert(item)) is not _DROP]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    return _DROP


def to_json_safe(value: Any) -> Any:
    """Convert supported graph values and omit values JSON cannot represent."""
    converted = _convert(value)
    return None if converted is _DROP else converted
