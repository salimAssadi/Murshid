"""
Single gateway for all LLM/embedding calls via LiteLLM.

Routes/services never talk to provider SDKs directly.
Config is injected (env defaults and/or workspace DB preferences).
Supports OpenAI-compatible endpoints and LiteLLM Proxy via api_base + api_key.
"""

from __future__ import annotations

import hashlib
import math
import os
import time
from typing import Any

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError
from app.core.llm_runtime import (
    LlmRuntimeConfig,
    is_gateway_model_id,
    normalize_litellm_model,
    provider_id_from_model,
    public_model_id,
    spec_for_model_prefix,
)


class LLMClient:
    def __init__(self, config: LlmRuntimeConfig | None = None) -> None:
        self.app_settings = get_settings()
        if config is None:
            config = LlmRuntimeConfig(
                llm_model=self.app_settings.llm_model,
                embedding_model=self.app_settings.embedding_model,
                embedding_dimensions=self.app_settings.embedding_dimensions,
                rag_top_k=self.app_settings.rag_top_k,
                mock_mode=self.app_settings.llm_mock_mode,
                source="defaults",
                api_base=self.app_settings.openai_api_base
                or self.app_settings.litellm_proxy_api_base,
                api_key=self.app_settings.openai_api_key
                or self.app_settings.litellm_proxy_api_key,
            )
        self.config = config
        self._llm_model = normalize_litellm_model(config.llm_model, config.api_base)
        self._embedding_model = normalize_litellm_model(
            config.embedding_model, config.api_base
        )
        self._sync_provider_env()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self.config.mock_mode:
            return [self._mock_embedding(text) for text in texts]

        self._require_credentials(self._embedding_model)
        try:
            from litellm import embedding
        except ImportError as exc:
            raise ValidationAppError("litellm is not installed") from exc

        kwargs: dict[str, Any] = {
            "model": self._embedding_model,
            "input": texts,
        }
        dimensions = self._embedding_request_dimensions()
        if dimensions is not None:
            kwargs["dimensions"] = dimensions
        kwargs.update(self._endpoint_kwargs(self._embedding_model))
        response = embedding(**kwargs)
        data = response["data"] if isinstance(response, dict) else response.data
        vectors: list[list[float]] = []
        for item in data:
            if isinstance(item, dict):
                vectors.append(list(item["embedding"]))
            else:
                vectors.append(list(item["embedding"]))
        expected = self.config.embedding_dimensions
        for vector in vectors:
            if len(vector) != expected:
                raise ValidationAppError(
                    f"Embedding model '{self._embedding_model}' returned "
                    f"{len(vector)} dimensions, expected {expected}."
                )
        return vectors

    def complete(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if self.config.mock_mode:
            answer = self._mock_completion(messages)
            latency_ms = int((time.perf_counter() - started) * 1000)
            return {
                "content": answer,
                "model": "mock-llm",
                "latency_ms": latency_ms,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            }

        self._require_credentials(self._llm_model)
        try:
            from litellm import completion
        except ImportError as exc:
            raise ValidationAppError("litellm is not installed") from exc

        kwargs: dict[str, Any] = {
            "model": self._llm_model,
            "messages": messages,
            "temperature": temperature,
        }
        if self._uses_custom_endpoint(self._llm_model):
            kwargs["stream"] = False
        kwargs.update(self._endpoint_kwargs(self._llm_model))
        response = completion(**kwargs)
        latency_ms = int((time.perf_counter() - started) * 1000)

        if isinstance(response, dict):
            content = response["choices"][0]["message"]["content"]
            usage = response.get("usage") or {}
            model = response.get("model", self.config.llm_model)
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
        else:
            content = response.choices[0].message.content
            usage = getattr(response, "usage", None)
            model = getattr(response, "model", self.config.llm_model)
            prompt_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
            completion_tokens = getattr(usage, "completion_tokens", 0) if usage else 0
            total_tokens = getattr(usage, "total_tokens", 0) if usage else 0

        return {
            "content": content or "",
            "model": model,
            "latency_ms": latency_ms,
            "prompt_tokens": prompt_tokens or 0,
            "completion_tokens": completion_tokens or 0,
            "total_tokens": total_tokens or 0,
        }

    def _uses_custom_endpoint(self, model: str) -> bool:
        """Workspace api_base/api_key apply to OpenAI-compatible, proxy, and Ollama."""
        public = public_model_id(model)
        if is_gateway_model_id(public) and self.config.api_base:
            return True
        prefix = provider_id_from_model(public)
        return prefix in {"openai", "litellm_proxy", "ollama"}

    def _embedding_request_dimensions(self) -> int | None:
        """Ask for 1536 only when the model default is larger than Murshid's column."""
        name = public_model_id(self.config.embedding_model).lower()
        if "gemini-embedding" in name:
            return self.config.embedding_dimensions
        return None

    def _endpoint_kwargs(self, model: str) -> dict[str, Any]:
        """Pass api_base/api_key per LiteLLM OpenAI-compatible + proxy docs."""
        if not self._uses_custom_endpoint(model):
            return {}
        kwargs: dict[str, Any] = {}
        if self.config.api_base:
            kwargs["api_base"] = self.config.api_base
        if self.config.api_key:
            kwargs["api_key"] = self.config.api_key
        return kwargs

    def _sync_provider_env(self) -> None:
        mapping = {
            "OPENAI_API_KEY": self.app_settings.openai_api_key,
            "ANTHROPIC_API_KEY": self.app_settings.anthropic_api_key,
            "GEMINI_API_KEY": self.app_settings.gemini_api_key,
            "GROQ_API_KEY": self.app_settings.groq_api_key,
            "COHERE_API_KEY": self.app_settings.cohere_api_key,
            "LITELLM_PROXY_API_KEY": self.app_settings.litellm_proxy_api_key,
            "LITELLM_PROXY_API_BASE": self.app_settings.litellm_proxy_api_base,
            "OPENAI_API_BASE": self.app_settings.openai_api_base,
            "OLLAMA_API_BASE": self.app_settings.ollama_api_base,
        }
        for env_name, value in mapping.items():
            if value and not os.environ.get(env_name):
                os.environ[env_name] = value

    def _require_credentials(self, model: str) -> None:
        if self.config.api_key and self._uses_custom_endpoint(model):
            return

        public = public_model_id(model)
        prefix = (
            "openai"
            if is_gateway_model_id(public)
            else provider_id_from_model(public)
        )
        spec = spec_for_model_prefix(prefix)
        if spec is None or spec.env_key is None:
            return

        if os.environ.get(spec.env_key):
            return

        raise ValidationAppError(
            f"{spec.env_key} is missing for model '{model}'. "
            "Set it in .env, pass workspace api_key, or enable LLM_MOCK_MODE=true"
        )

    def _mock_embedding(self, text: str) -> list[float]:
        dim = self.config.embedding_dimensions
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        seed = digest
        while len(values) < dim:
            for byte in seed:
                values.append((byte / 255.0) * 2 - 1)
                if len(values) >= dim:
                    break
            seed = hashlib.sha256(seed).digest()
        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]

    def _mock_completion(self, messages: list[dict[str, str]]) -> str:
        user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        question = user_msg
        if "Question:" in user_msg:
            question = user_msg.split("Question:", 1)[1].strip()
            question = question.split("\n", 1)[0].strip()
        combined = "\n".join(m.get("content", "") for m in messages)
        if "[1]" in combined and "No sources found." not in combined:
            return (
                "Based on the provided sources, here is a concise answer. [1]\n\n"
                f"(mock response for: {question[:120]})"
            )
        return (
            "I don't have enough information in the current documents to answer that."
        )
