"""
Application settings.

Think of this as Laravel's config/ + .env combined into one typed object.
Every secret and environment-specific value lives here — never hardcode them.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Murshid"
    app_env: str = "local"
    debug: bool = True

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # SQLAlchemy URL, e.g. postgresql+psycopg://user:pass@host:5432/db
    database_url: str = "postgresql+psycopg://murshid:murshid@localhost:5432/murshid"

    # Auth / JWT — never commit real secrets; override via .env
    jwt_secret: str = "change-me-in-env-to-a-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 24 hours for local learning

    # Phase 2 — document ingestion
    upload_dir: str = "/data/uploads"
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
    chunk_size: int = 800
    chunk_overlap: int = 100


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton (like a service container binding)."""
    return Settings()
