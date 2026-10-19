"""Application configuration via pydantic-settings.

All settings are loaded from environment variables (or .env file).
Two database URLs are maintained:
  - DATABASE_URL_ADMIN: superuser connection for migrations (owns tables)
  - DATABASE_URL_APP: restricted govrag_app role for the application (RLS enforced)
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Database ---
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "govrag"
    db_superuser: str = "govrag_admin"
    db_superuser_password: str = "admin_dev_password"
    db_app_user: str = "govrag_app"
    db_app_password: str = "app_dev_password"

    @property
    def database_url_admin(self) -> str:
        """Superuser connection URL — used by Alembic migrations only."""
        return (
            f"postgresql+asyncpg://{self.db_superuser}:{self.db_superuser_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_app(self) -> str:
        """Restricted application connection URL — RLS enforced."""
        return (
            f"postgresql+asyncpg://{self.db_app_user}:{self.db_app_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_admin_sync(self) -> str:
        """Synchronous superuser URL for Alembic."""
        return (
            f"postgresql://{self.db_superuser}:{self.db_superuser_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    # --- JWT ---
    jwt_secret: str = "change-me-to-a-random-secret-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 30

    # --- LLM Providers ---
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""

    # --- Application ---
    app_env: str = "development"
    log_level: str = "INFO"

    # --- Models ---
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
