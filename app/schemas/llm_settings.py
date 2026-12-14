"""API contracts for workspace LLM preferences + provider/model catalogs."""

from pydantic import BaseModel, Field, field_validator


class WorkspaceLlmSettingsUpdate(BaseModel):
    llm_model: str | None = Field(default=None, max_length=120)
    embedding_model: str | None = Field(default=None, max_length=120)
    embedding_dimensions: int | None = Field(default=None, ge=1, le=4096)
    rag_top_k: int | None = Field(default=None, ge=1, le=20)
    api_base: str | None = Field(default=None, max_length=500)
    # Write-only: set to store/override; send empty string to clear.
    api_key: str | None = Field(default=None, max_length=2000)

    @field_validator("api_base")
    @classmethod
    def normalize_api_base(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().rstrip("/")
        return cleaned or None


class WorkspaceLlmSettingsResponse(BaseModel):
    workspace_id: int
    llm_model: str
    embedding_model: str
    embedding_dimensions: int
    rag_top_k: int
    mock_mode: bool
    source: str
    chat_provider: str
    embedding_provider: str
    api_base: str | None = None
    has_api_key: bool = False
    # Which env key would be used if workspace api_key is empty
    resolved_env_key: str | None = None


class LlmProviderCatalogItem(BaseModel):
    id: str
    display_name: str
    litellm_prefix: str | None
    env_key: str | None
    env_api_base_key: str | None = None
    chat_models: list[str]
    embedding_models: list[str]
    requires_api_base: bool = False
    supports_custom_api_base: bool = False
    docs_url: str | None = None
    notes: str = ""


class LlmModelCatalogItem(BaseModel):
    model: str
    provider_id: str
    kind: str
