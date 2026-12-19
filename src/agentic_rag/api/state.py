"""UI-friendly summaries of the persisted graph state."""

from agentic_rag.config import settings
from agentic_rag.api.models import StateSummary


def state_summary(values: dict) -> StateSummary:
    code_check = values.get("code_check")
    return StateSummary(
        route=values.get("route"),
        route_confidence=values.get("route_confidence", 0.0),
        help_mode=values.get("help_mode"),
        hint_level=values.get("hint_level", 0),
        retry_count=values.get("retry_count", 0),
        max_retries=settings.max_retries,
        max_hint_level=settings.max_hint_level,
        low_confidence=bool(values.get("low_confidence", False)),
        code_check=code_check if isinstance(code_check, dict) else {},
    )
