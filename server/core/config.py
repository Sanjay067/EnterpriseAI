"""Application configuration via pydantic-settings.

Cloud deployment uses Supabase (PostgreSQL 16 + pgvector).
LLM services:
  - Google Gemini: text-embedding-004 (embeddings) + gemini-1.5-flash (generation)
  - Groq: llama-3.1-70b-versatile (reasoning, reranking, query expansion)
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings — all values loaded from .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # Supabase (Cloud PostgreSQL 16 + pgvector)
    # Set SUPABASE_DB_URL to override all individual DB fields.
    # -------------------------------------------------------------------------
    supabase_db_url: str = ""
    supabase_db_url_sync: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""

    # Fallback: local PostgreSQL (used only when supabase_db_url is empty)
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "govrag"
    db_superuser: str = "govrag_admin"
    db_superuser_password: str = "admin_dev_password"
    db_app_user: str = "govrag_app"
    db_app_password: str = "app_dev_password"

    @property
    def database_url_admin(self) -> str:
        """Async superuser URL — Alembic migrations + schema management."""
        if self.supabase_db_url:
            return self.supabase_db_url
        return (
            f"postgresql+asyncpg://{self.db_superuser}:{self.db_superuser_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_app(self) -> str:
        """Async application URL — RLS enforced via govrag_app role.

        On Supabase we connect as the superuser (postgres) but rely on
        RLS + SET LOCAL session variables for the trust boundary.
        On local dev we use a separate restricted role.
        """
        if self.supabase_db_url:
            return self.supabase_db_url
        return (
            f"postgresql+asyncpg://{self.db_app_user}:{self.db_app_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_admin_sync(self) -> str:
        """Sync superuser URL — Alembic offline mode."""
        if self.supabase_db_url_sync:
            return self.supabase_db_url_sync
        return (
            f"postgresql://{self.db_superuser}:{self.db_superuser_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def is_cloud(self) -> bool:
        """True when running against Supabase cloud."""
        return bool(self.supabase_db_url)

    # -------------------------------------------------------------------------
    # LLM Providers
    # -------------------------------------------------------------------------
    gemini_api_key: str = ""
    groq_api_key: str = ""

    # -------------------------------------------------------------------------
    # Model Configuration
    # -------------------------------------------------------------------------
    embedding_model: str = "models/gemini-embedding-001"
    embedding_dimensions: int = 768
    generation_model: str = "gemini-3.5-flash"
    reranker_model: str = "qwen/qwen3.8-27b"

    # -------------------------------------------------------------------------
    # JWT
    # -------------------------------------------------------------------------
    jwt_secret: str = "change-me-to-a-cryptographically-random-secret"
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 60

    # -------------------------------------------------------------------------
    # Application
    # -------------------------------------------------------------------------
    app_env: str = "development"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
