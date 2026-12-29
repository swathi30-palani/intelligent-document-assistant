"""Central application settings.

All values come from environment variables (or the `.env` file in the project
root). Everything else in the project should import from `config`, never read
`os.environ` directly.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

PLACEHOLDER_MARKERS = ("your_", "_here")


def is_placeholder(value: str) -> bool:
    """True if a value is empty or still the template placeholder."""
    value = (value or "").strip()
    return not value or any(marker in value for marker in PLACEHOLDER_MARKERS)


class Settings(BaseSettings):
    """Typed view over the environment."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Google Gemini ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    gemini_max_output_tokens: int = Field(default=2048, gt=0)

    # --- Qdrant local persistent storage ---
    qdrant_path: str = "data/qdrant"
    qdrant_collection: str = "document_chunks"

    # --- Hugging Face ---
    hf_token: str = ""
    hf_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    hf_embedding_dim: int = Field(default=384, gt=0)
    hf_sparse_model: str = "Qdrant/bm25"
    hf_reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # --- SQLite ---
    sqlite_db_path: str = "data/db/app.db"

    # --- Retrieval defaults ---
    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)
    retrieval_top_k: int = Field(default=20, gt=0)
    rerank_candidates: int = Field(default=20, gt=0)
    rerank_top_n: int = Field(default=5, gt=0)
    rrf_constant: float = Field(default=60.0, gt=0)

    # --- Authentication ---
    bcrypt_rounds: int = Field(default=12, ge=10, le=15)
    session_timeout_minutes: int = Field(default=30, gt=0)
    max_failed_logins: int = Field(default=5, gt=0)
    lockout_minutes: int = Field(default=5, gt=0)

    # --- App ---
    app_env: str = "development"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return the cached Settings instance."""
    return Settings()
