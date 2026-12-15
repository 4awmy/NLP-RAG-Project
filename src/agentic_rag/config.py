"""Environment-backed application settings."""
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str | None = os.getenv("LLM_BASE_URL") or None
    model_name: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    embed_model: str = os.getenv("EMBED_MODEL", "text-embedding-3-small")
    max_retries: int = int(os.getenv("MAX_RETRIES", "2"))
    router_confidence_threshold: float = float(os.getenv("ROUTER_CONFIDENCE_THRESHOLD", "0.70"))
    retrieval_score_threshold: float = float(os.getenv("RETRIEVAL_SCORE_THRESHOLD", "0.35"))
    answer_groundedness_threshold: float = float(os.getenv("ANSWER_GROUNDEDNESS_THRESHOLD", "0.70"))
    top_k: int = int(os.getenv("TOP_K", "4"))
    vector_store_dir: str = os.getenv("VECTOR_STORE_DIR", "data/index")
    collection_name: str = os.getenv("COLLECTION_NAME", "agentic-rag")

settings = Settings()
