"""Environment-backed application settings."""
import os
from dataclasses import dataclass, field
from typing import Literal

from dotenv import load_dotenv

load_dotenv()


def _read_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).strip().lower()
    if value not in {"true", "false"}:
        raise ValueError(f"{name} must be 'true' or 'false', got {value!r}")
    return value == "true"


def _read_search_type() -> Literal["similarity", "mmr"]:
    value = os.getenv("SEARCH_TYPE", "similarity")
    if value not in {"similarity", "mmr"}:
        raise ValueError(f"SEARCH_TYPE must be 'similarity' or 'mmr', got {value!r}")
    return value


@dataclass(frozen=True)
class Settings:
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str | None = os.getenv("LLM_BASE_URL") or None
    model_name: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    router_model: str = os.getenv("ROUTER_MODEL", os.getenv("MODEL_NAME", "gpt-4o-mini"))
    grader_model: str = os.getenv("GRADER_MODEL", os.getenv("MODEL_NAME", "gpt-4o-mini"))
    judge_model: str = os.getenv("JUDGE_MODEL", os.getenv("MODEL_NAME", "gpt-4o-mini"))
    embed_model: str = os.getenv("EMBED_MODEL", "text-embedding-3-small")
    llm_http_retries: int = int(os.getenv("LLM_HTTP_RETRIES", "3"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "2"))
    max_hint_level: int = int(os.getenv("MAX_HINT_LEVEL", "3"))
    review_all_answers: bool = _read_bool("REVIEW_ALL_ANSWERS", "true")
    router_confidence_threshold: float = float(os.getenv("ROUTER_CONFIDENCE_THRESHOLD", "0.70"))
    answer_groundedness_threshold: float = float(os.getenv("ANSWER_GROUNDEDNESS_THRESHOLD", "0.70"))
    top_k: int = int(os.getenv("TOP_K", "4"))
    fetch_k: int = int(os.getenv("FETCH_K", "40"))
    search_type: Literal["similarity", "mmr"] = _read_search_type()
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    index_dir: str = os.getenv("INDEX_DIR", "data/index")
    checkpoint_path: str = os.getenv("CHECKPOINT_PATH", "data/checkpoints.sqlite")
    cpp_compiler: str = os.getenv("CPP_COMPILER", "g++")
    cpp_std: str = os.getenv("CPP_STD", "c++17")
    compile_timeout: int = int(os.getenv("COMPILE_TIMEOUT", "10"))
    cors_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
            if origin.strip()
        ]
    )
    fake_mode: bool = _read_bool("FAKE_MODE", "false")

settings = Settings()
