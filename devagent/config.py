"""Central configuration via environment variables or .env file."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
INDEX_DIR = DATA_DIR / "index"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
AUDIT_LOG = BASE_DIR / "audit.log"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Ollama
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_llm_model: str = Field(default="deepseek-coder:6.7b")
    ollama_embed_model: str = Field(default="nomic-embed-text")

    # RAG
    chroma_collection: str = Field(default="devagent")
    rag_top_k: int = Field(default=6)
    chunk_size: int = Field(default=512)
    chunk_overlap: int = Field(default=64)

    # LLM generation
    llm_temperature: float = Field(default=0.1)   # low = deterministic code
    llm_max_tokens: int = Field(default=4096)
    llm_context_window: int = Field(default=8192)

    # Security
    enable_secrets_scan: bool = Field(default=True)
    enable_audit_log: bool = Field(default=True)
    max_prompt_length: int = Field(default=8000)

    # Paths the agent is allowed to index (comma-separated)
    allowed_index_paths: str = Field(default="")

    @property
    def allowed_paths(self) -> list[Path]:
        if not self.allowed_index_paths:
            return []
        return [Path(p.strip()).expanduser() for p in self.allowed_index_paths.split(",")]


settings = Settings()
