"""Factories for chat and embedding clients."""
from functools import cache
from typing import Literal

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from agentic_rag.config import settings

LLMRole = Literal["router", "grader", "generator", "judge"]


@cache
def get_llm(role: LLMRole):
    if not settings.llm_api_key:
        raise RuntimeError("Set LLM_API_KEY in your environment before creating the LLM.")

    model_by_role = {
        "router": settings.router_model,
        "grader": settings.grader_model,
        "generator": settings.model_name,
        "judge": settings.judge_model,
    }
    if role not in model_by_role:
        raise ValueError(f"Unknown LLM role: {role}")

    temperature = 0.2 if role == "generator" else 0.0
    return ChatOpenAI(
        model=model_by_role[role],
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        temperature=temperature,
        max_retries=settings.llm_http_retries,
    )


def get_embeddings():
    if not settings.llm_api_key:
        raise RuntimeError("Set LLM_API_KEY in your environment before creating embeddings.")
    return OpenAIEmbeddings(
        model=settings.embed_model,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        max_retries=settings.llm_http_retries,
    )
