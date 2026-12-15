"""Factories for chat and embedding clients."""
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from agentic_rag.config import settings

def get_llm():
    if not settings.llm_api_key:
        raise RuntimeError("Set LLM_API_KEY in your environment before creating the LLM.")
    return ChatOpenAI(model=settings.model_name, api_key=settings.llm_api_key,
                      base_url=settings.llm_base_url, max_retries=settings.max_retries)

def get_embeddings():
    if not settings.llm_api_key:
        raise RuntimeError("Set LLM_API_KEY in your environment before creating embeddings.")
    return OpenAIEmbeddings(model=settings.embed_model, api_key=settings.llm_api_key,
                            base_url=settings.llm_base_url)
