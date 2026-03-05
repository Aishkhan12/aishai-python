"""LLM factory - Ollama Mistral for local inference."""

from langchain_community.llms import Ollama

from app.config import settings


def get_llm() -> Ollama:
    """Return configured Ollama LLM (Mistral)."""
    return Ollama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=0.2,
    )
