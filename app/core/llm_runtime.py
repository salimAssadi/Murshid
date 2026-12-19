"""
LLM runtime configuration — provider catalog + resolved settings.

- Secrets: prefer process env; workspace may store an override key for custom endpoints.
- Selectable preferences (models, top_k, api_base) may come from DB per workspace.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProviderSpec:
    """Known provider metadata for validation, UI catalog, and credential hints."""

    id: str
    display_name: str
    # LiteLLM model prefix (e.g. openai, litellm_proxy). None = meta/docs-only entry.
    litellm_prefix: str | None
    env_key: str | None
    env_api_base_key: str | None = None
    chat_models: tuple[str, ...] = ()
    embedding_models: tuple[str, ...] = ()
    requires_api_base: bool = False
    supports_custom_api_base: bool = False
    docs_url: str | None = None
    notes: str = ""


# Curated Murshid catalog (not every LiteLLM provider).
PROVIDER_CATALOG: dict[str, ProviderSpec] = {
    "openai": ProviderSpec(
        id="openai",
        display_name="OpenAI",
        litellm_prefix="openai",
        env_key="OPENAI_API_KEY",
        env_api_base_key="OPENAI_API_BASE",
        chat_models=(
            "openai/gpt-4o-mini",
            "openai/gpt-4o",
            "openai/gpt-4.1-mini",
            "openai/gpt-4.1",
            "openai/o4-mini",
        ),
        embedding_models=(
            "openai/text-embedding-3-small",
            "openai/text-embedding-3-large",
        ),
        supports_custom_api_base=True,
        docs_url="https://docs.litellm.ai/docs/providers/openai",
        notes="Official OpenAI. Optional OPENAI_API_BASE for a global compatible endpoint.",
    ),
    "openai_compatible": ProviderSpec(
        id="openai_compatible",
        display_name="OpenAI-Compatible (vLLM, LocalAI, custom)",
        litellm_prefix="openai",
        env_key="OPENAI_API_KEY",
        env_api_base_key="OPENAI_API_BASE",
        chat_models=(
            "mistral",
            "llama3.2",
            "qwen2.5",
            "GPT-J",
            "ag/gemini-2.5-flash-lite",
            "ag/gemini-4-hydrogen-medium",
        ),
        embedding_models=(
            "nomic-embed-text",
            "GPT-J",
            "ag/gemini-embedding-001",
        ),
        requires_api_base=True,
        supports_custom_api_base=True,
        docs_url="https://docs.litellm.ai/docs/providers/openai_compatible",
        notes=(
            "Store and send the gateway model id as-is, for example "
            "ag/gemini-2.5-flash-lite, together with api_base. "
            "Murshid adds the LiteLLM openai/ routing prefix only on the "
            "internal call; 9router still receives ag/gemini-2.5-flash-lite. "
            "Embeddings on the same gateway: ag/gemini-embedding-001. "
            "LiteLLM always wants an api_key; some servers accept a dummy value."
        ),
    ),
    "litellm_proxy": ProviderSpec(
        id="litellm_proxy",
        display_name="LiteLLM Proxy (LLM Gateway)",
        litellm_prefix="litellm_proxy",
        env_key="LITELLM_PROXY_API_KEY",
        env_api_base_key="LITELLM_PROXY_API_BASE",
        chat_models=(
            "litellm_proxy/gpt-4o-mini",
            "litellm_proxy/claude-sonnet",
            "litellm_proxy/your-model-name",
        ),
        embedding_models=(
            "litellm_proxy/text-embedding-3-small",
            "litellm_proxy/your-embedding-model",
        ),
        requires_api_base=True,
        supports_custom_api_base=True,
        docs_url="https://docs.litellm.ai/docs/providers/litellm_proxy",
        notes="Route via litellm_proxy/<deployment-name> with proxy URL + key.",
    ),
    "anthropic": ProviderSpec(
        id="anthropic",
        display_name="Anthropic",
        litellm_prefix="anthropic",
        env_key="ANTHROPIC_API_KEY",
        chat_models=(
            "anthropic/claude-sonnet-4-5",
            "anthropic/claude-haiku-4-5",
            "anthropic/claude-opus-4-5",
        ),
        docs_url="https://docs.litellm.ai/docs/providers/anthropic",
    ),
    "gemini": ProviderSpec(
        id="gemini",
        display_name="Google Gemini",
        litellm_prefix="gemini",
        env_key="GEMINI_API_KEY",
        chat_models=(
            "gemini/gemini-2.0-flash",
            "gemini/gemini-2.5-flash",
            "gemini/gemini-2.5-flash-lite",
            "gemini/gemini-2.5-pro",
        ),
        embedding_models=(
            "gemini/gemini-embedding-001",
            "gemini/gemini-embedding-2",
        ),
        docs_url="https://docs.litellm.ai/docs/providers/gemini",
        notes=(
            "Google has no embedding model named lite. "
            "Use gemini/gemini-embedding-001 for text RAG; "
            "request 1536 dimensions to match Murshid pgvector."
        ),
    ),
    "groq": ProviderSpec(
        id="groq",
        display_name="Groq",
        litellm_prefix="groq",
        env_key="GROQ_API_KEY",
        chat_models=(
            "groq/llama-3.3-70b-versatile",
            "groq/llama-3.1-8b-instant",
            "groq/mixtral-8x7b-32768",
        ),
        docs_url="https://docs.litellm.ai/docs/providers/groq",
    ),
    "cohere": ProviderSpec(
        id="cohere",
        display_name="Cohere",
        litellm_prefix="cohere",
        env_key="COHERE_API_KEY",
        chat_models=("cohere/command-r-plus", "cohere/command-r"),
        embedding_models=("cohere/embed-english-v3.0", "cohere/embed-multilingual-v3.0"),
        docs_url="https://docs.litellm.ai/docs/providers/cohere",
    ),
    "ollama": ProviderSpec(
        id="ollama",
        display_name="Ollama (local)",
        litellm_prefix="ollama",
        env_key=None,
        env_api_base_key="OLLAMA_API_BASE",
        chat_models=("ollama/llama3.2", "ollama/mistral", "ollama/qwen2.5"),
        embedding_models=("ollama/nomic-embed-text",),
        supports_custom_api_base=True,
        docs_url="https://docs.litellm.ai/docs/providers/ollama",
        notes="Local models. Optional OLLAMA_API_BASE / workspace api_base.",
    ),
}


# Prefixes that are valid in model strings (excludes meta catalog ids).
LITELLM_PREFIXES: frozenset[str] = frozenset(
    {
        spec.litellm_prefix
        for spec in PROVIDER_CATALOG.values()
        if spec.litellm_prefix is not None
    }
)


@dataclass(frozen=True, slots=True)
class LlmRuntimeConfig:
    """Resolved config used by LLMClient for one request/workspace scope."""

    llm_model: str
    embedding_model: str
    embedding_dimensions: int
    rag_top_k: int
    mock_mode: bool
    source: str  # "defaults" | "workspace"
    api_base: str | None = None
    api_key: str | None = None


@dataclass(frozen=True, slots=True)
class ModelCatalogItem:
    model: str
    provider_id: str
    kind: str  # chat | embedding


def provider_id_from_model(model: str) -> str:
    if "/" in model:
        return model.split("/", 1)[0].strip().lower()
    return "openai"


def public_model_id(model: str) -> str:
    """Return the id shown to users and stored in workspace settings.

    Older rows may still contain the LiteLLM wrapper ``openai/ag/...``.
    Strip that wrapper so the catalog, UI, and gateway all use ``ag/...``.
    Official OpenAI ids such as ``openai/gpt-4o-mini`` stay unchanged.
    """
    cleaned = model.strip()
    if not cleaned.lower().startswith("openai/"):
        return cleaned
    rest = cleaned.split("/", 1)[1].strip()
    if "/" not in rest:
        return cleaned
    inner_prefix = rest.split("/", 1)[0].strip().lower()
    if inner_prefix in LITELLM_PREFIXES:
        return cleaned
    return rest


def catalog_provider_id(model: str, api_base: str | None = None) -> str:
    """Provider badge for a stored model id."""
    public = public_model_id(model)
    prefix = provider_id_from_model(public) if "/" in public else ""
    if prefix in LITELLM_PREFIXES:
        spec = spec_for_model_prefix(prefix)
        return spec.id if spec else prefix
    return "openai_compatible"


def is_gateway_model_id(model: str) -> bool:
    public = public_model_id(model)
    if not public:
        return False
    if "/" not in public:
        return True
    return provider_id_from_model(public) not in LITELLM_PREFIXES


def normalize_litellm_model(model: str, api_base: str | None) -> str:
    """Map a gateway model id onto a LiteLLM provider/model string.

    LiteLLM treats the first path segment as the provider. Custom OpenAI-compatible
    gateways often expose ids such as ``ag/gemini-2.5-flash-lite``. With an
    api_base those ids are called as ``openai/<gateway-id>`` so LiteLLM
    strips only the ``openai/`` prefix and forwards the original id.
    Known LiteLLM prefixes are left unchanged.
    """
    cleaned = public_model_id(model)
    if not cleaned or not api_base:
        return cleaned
    if "/" in cleaned and provider_id_from_model(cleaned) in LITELLM_PREFIXES:
        return cleaned
    return f"openai/{cleaned}"


def list_provider_catalog() -> list[ProviderSpec]:
    return list(PROVIDER_CATALOG.values())


def list_model_catalog() -> list[ModelCatalogItem]:
    items: list[ModelCatalogItem] = []
    seen: set[tuple[str, str]] = set()
    for spec in PROVIDER_CATALOG.values():
        for model in spec.chat_models:
            key = (model, "chat")
            if key not in seen:
                seen.add(key)
                items.append(
                    ModelCatalogItem(model=model, provider_id=spec.id, kind="chat")
                )
        for model in spec.embedding_models:
            key = (model, "embedding")
            if key not in seen:
                seen.add(key)
                items.append(
                    ModelCatalogItem(
                        model=model, provider_id=spec.id, kind="embedding"
                    )
                )
    return items


def spec_for_model_prefix(prefix: str) -> ProviderSpec | None:
    """Resolve a LiteLLM prefix to a primary provider spec (not meta-only)."""
    if prefix in PROVIDER_CATALOG and PROVIDER_CATALOG[prefix].litellm_prefix == prefix:
        return PROVIDER_CATALOG[prefix]
    for spec in PROVIDER_CATALOG.values():
        if spec.litellm_prefix == prefix and spec.id == prefix:
            return spec
    for spec in PROVIDER_CATALOG.values():
        if spec.litellm_prefix == prefix:
            return spec
    return None
