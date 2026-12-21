"""
Application settings from environment / .env.

Typed defaults for the process. Workspace-selectable LLM preferences live in DB
and are resolved by LlmConfigService (secrets never go in the database).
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
    # Local default; Docker Compose overrides to /data/uploads
    upload_dir: str = "./data/uploads"
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
    chunk_size: int = 800
    chunk_overlap: int = 100

    # Phase 3/4 — OpenAI SDK / LangChain / Knowledge Plane
    # Official OpenAI: openai/<model>
    # OpenAI-compatible gateways such as 9router: api_base + gateway model id
    # LiteLLM Proxy remains supported only as an OpenAI-compatible base_url
    openai_api_key: str | None = None
    openai_api_base: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    cohere_api_key: str | None = None
    litellm_proxy_api_key: str | None = None
    litellm_proxy_api_base: str | None = None
    ollama_api_base: str | None = None
    llm_model: str = "openai/gpt-4o-mini"
    embedding_model: str = "openai/text-embedding-3-small"
    embedding_dimensions: int = 1536
    rag_top_k: int = 5
    rag_candidate_k: int = 12
    rag_min_evidence_score: float = 0.12
    rag_min_dense_score: float = 0.25
    rag_rrf_k: int = 60
    # When true: deterministic fake embeddings/answers (for tests / offline)
    llm_mock_mode: bool = False
    # postgres = durable short-term memory; memory = process RAM (tests)
    agent_checkpoint_backend: str = "postgres"
    # postgres = durable long-term Store; memory = process RAM (tests)
    agent_store_backend: str = "postgres"
    # Hard cap on tool-calling steps for one task turn.
    agent_max_steps: int = 6
    # LangSmith tracing stays off unless both the flag and a key are set.
    langsmith_tracing: bool = False
    langsmith_api_key: str | None = None
    langsmith_project: str = "murshid"
    langsmith_endpoint: str | None = None
    # JSON object: {"model-id": {"input_per_1k": 0.15, "output_per_1k": 0.60}}
    llm_price_table: dict[str, dict[str, float]] = {}


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton (like a service container binding)."""
    return Settings()
