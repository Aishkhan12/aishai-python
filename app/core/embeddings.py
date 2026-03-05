"""Embedding model factory - Ollama for local embeddings."""

from langchain_community.embeddings import OllamaEmbeddings

from app.config import settings


def get_embeddings() -> OllamaEmbeddings:
    """Return configured Ollama embeddings (stored locally via ChromaDB)."""
    return OllamaEmbeddings(
        base_url=settings.ollama_base_url,
        model=settings.embedding_model,
    )
