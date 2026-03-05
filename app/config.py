"""Application configuration via environment variables."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # App
    app_name: str = "AISHAI (Advanced Intelligent System for Hybrid Artificial Intelligence)"
    debug: bool = False
    environment: str = "production"
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Ollama
    ollama_base_url: str = os.getenv("RAG_OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = "mistral"

    # Embeddings
    embedding_model: str = "nomic-embed-text"

    # ChromaDB - persistent vector storage
    chroma_persist_directory: str = "data/chroma_db"
    chroma_collection_name: str = "rag_documents"

    # Feedback storage
    feedback_file: str = "data/feedback.jsonl"

    # RAG
    top_k_retrieve: int = 4
    chunk_size: int = 500
    chunk_overlap: int = 50

    # Auto web fallback
    auto_web_fallback: bool = True
    auto_train_after_web: bool = True
    web_search_max_results: int = 5

    # Per-user memory and conversation (file-based persistence)
    memory_dir: str = "data/memory"
    conversations_dir: str = "data/conversations"
    conversation_max_turns: int = 10
    memory_max_entries_per_user: int = 50

    # Request tracing
    request_id_header: str = "X-Request-ID"

    # Admin auth (for /admin UI)
    admin_username: str = "admin"
    admin_password: str = "admin123"

    @property
    def chroma_path(self) -> Path:
        return Path(self.chroma_persist_directory)

    @property
    def feedback_path(self) -> Path:
        return Path(self.feedback_file)

    @property
    def memory_path(self) -> Path:
        return Path(self.memory_dir)

    @property
    def conversations_path(self) -> Path:
        return Path(self.conversations_dir)

    class Config:
        env_prefix = "RAG_"
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
