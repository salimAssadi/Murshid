"""
Single gateway for chat completions and embeddings.

Transport uses the official OpenAI SDK, including a custom ``base_url`` for
OpenAI-compatible gateways such as 9router. Chat calls go through LangChain
``ChatOpenAI``. Routes and feature services never talk to provider SDKs.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
import time
from collections.abc import Sequence
from typing import Any, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from openai import OpenAI, OpenAIError

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError
from app.services.llm.mock_tools import mock_tool_decision
from app.services.llm.registry import (
    LlmRuntimeConfig,
    is_gateway_model_id,
    openai_sdk_model_id,
    provider_id_from_model,
    public_model_id,
    spec_for_model_prefix,
)

logger = logging.getLogger(__name__)

_NATIVE_PROVIDER_PREFIXES = frozenset({"anthropic", "gemini", "groq", "cohere"})

ChatMessage = dict[str, str]


class CompletionResult(TypedDict):
    content: str
    model: str
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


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
        self._chat_model = openai_sdk_model_id(config.llm_model)
        self._embedding_model = openai_sdk_model_id(config.embedding_model)
        self._openai_client: OpenAI | None = None
        self._chat_clients: dict[float, ChatOpenAI] = {}
        self._prompt_tokens = 0
        self._completion_tokens = 0
        self._total_tokens = 0
        self._latency_ms = 0

    def usage_snapshot(self) -> dict[str, int]:
        return {
            "prompt_tokens": self._prompt_tokens,
            "completion_tokens": self._completion_tokens,
            "total_tokens": self._total_tokens,
            "latency_ms": self._latency_ms,
        }

    def _record_chat_usage(self, payload: dict[str, Any]) -> None:
        self._prompt_tokens += int(payload.get("prompt_tokens") or 0)
        self._completion_tokens += int(payload.get("completion_tokens") or 0)
        self._total_tokens += int(payload.get("total_tokens") or 0)
        self._latency_ms += int(payload.get("latency_ms") or 0)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self.config.mock_mode:
            return [self._mock_embedding(text) for text in texts]

        self._require_openai_compatible(self.config.embedding_model)
        self._require_credentials()

        request: dict[str, Any] = {
            "model": self._embedding_model,
            "input": texts,
        }
        dimensions = self._embedding_request_dimensions()
        if dimensions is not None:
            request["dimensions"] = dimensions

        try:
            response = self._get_openai_client().embeddings.create(**request)
        except OpenAIError as exc:
            logger.exception("Embedding request failed")
            raise ValidationAppError("Embedding request failed") from exc

        vectors = [list(item.embedding) for item in response.data]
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
        messages: Sequence[ChatMessage | BaseMessage],
        temperature: float = 0.1,
    ) -> CompletionResult:
        started = time.perf_counter()
        langchain_messages = self._to_langchain_messages(messages)
        if self.config.mock_mode:
            mock_messages = self._as_chat_messages(langchain_messages)
            payload = {
                "content": self._mock_completion(mock_messages),
                "model": "mock-llm",
                "latency_ms": int((time.perf_counter() - started) * 1000),
                "prompt_tokens": 11,
                "completion_tokens": 7,
                "total_tokens": 18,
            }
            self._record_chat_usage(payload)
            return payload

        self._require_openai_compatible(self.config.llm_model)
        self._require_credentials()

        try:
            response = self._get_chat_client(temperature).invoke(langchain_messages)
        except Exception as exc:
            # ChatOpenAI surfaces provider, transport, and parsing failures.
            logger.exception("Chat request failed")
            raise ValidationAppError("Chat request failed") from exc

        payload = self._completion_payload(
            response,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        self._record_chat_usage(payload)
        return payload

    def complete_with_tools(
        self,
        *,
        messages: Sequence[ChatMessage | BaseMessage],
        tools: list[dict[str, Any]],
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        """Return either one tool call or a final answer."""
        started = time.perf_counter()
        langchain_messages = self._to_langchain_messages(messages)
        if self.config.mock_mode:
            decision = mock_tool_decision(langchain_messages)
            decision.update(
                {
                    "model": "mock-llm",
                    "latency_ms": int((time.perf_counter() - started) * 1000),
                    "prompt_tokens": 11,
                    "completion_tokens": 7,
                    "total_tokens": 18,
                }
            )
            self._record_chat_usage(decision)
            return decision

        self._require_openai_compatible(self.config.llm_model)
        self._require_credentials()
        try:
            response = self._get_chat_client(temperature).bind_tools(tools).invoke(
                langchain_messages
            )
        except Exception as exc:
            logger.exception("Tool-calling chat request failed")
            raise ValidationAppError("Chat request failed") from exc

        payload = self._completion_payload(
            response,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        self._record_chat_usage(payload)
        tool_calls = getattr(response, "tool_calls", None) or []
        if tool_calls:
            first = tool_calls[0]
            arguments = first.get("args") if isinstance(first, dict) else {}
            return {
                "type": "tool",
                "name": str(first.get("name") or ""),
                "arguments": arguments if isinstance(arguments, dict) else {},
                "call_id": str(first.get("id") or ""),
                **payload,
            }
        return {"type": "answer", **payload}

    def _get_openai_client(self) -> OpenAI:
        if self._openai_client is None:
            self._openai_client = OpenAI(**self._sdk_kwargs())
        return self._openai_client

    def _get_chat_client(self, temperature: float) -> ChatOpenAI:
        client = self._chat_clients.get(temperature)
        if client is None:
            client = ChatOpenAI(
                model=self._chat_model,
                temperature=temperature,
                **self._sdk_kwargs(),
            )
            self._chat_clients[temperature] = client
        return client

    def _sdk_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {"api_key": self._resolved_api_key()}
        base_url = self._resolved_api_base()
        if base_url:
            kwargs["base_url"] = base_url
        return kwargs

    def _resolved_api_base(self) -> str | None:
        base_url = self.config.api_base or self.app_settings.openai_api_base
        if not base_url:
            return None
        return base_url.strip().rstrip("/")

    def _resolved_api_key(self) -> str | None:
        return (
            self.config.api_key
            or self.app_settings.openai_api_key
            or self.app_settings.litellm_proxy_api_key
        )

    def _embedding_request_dimensions(self) -> int | None:
        """Request 1536 only when the model default exceeds the pgvector column."""
        model_name = public_model_id(self.config.embedding_model).lower()
        if "gemini-embedding" in model_name:
            return self.config.embedding_dimensions
        return None

    def _require_openai_compatible(self, model: str) -> None:
        public = public_model_id(model)
        prefix = provider_id_from_model(public) if "/" in public else "openai"
        if prefix in _NATIVE_PROVIDER_PREFIXES and not self._resolved_api_base():
            raise ValidationAppError(
                f"Model '{public}' requires an OpenAI-compatible api_base, "
                "such as 9router."
            )

    def _require_credentials(self) -> None:
        if self._resolved_api_key():
            return
        public = public_model_id(self.config.llm_model)
        prefix = (
            "openai"
            if is_gateway_model_id(public)
            else provider_id_from_model(public)
        )
        spec = spec_for_model_prefix(prefix)
        env_key = spec.env_key if spec else "OPENAI_API_KEY"
        raise ValidationAppError(
            f"{env_key} is missing for model '{public}'. "
            "Set it in .env, pass workspace api_key, or enable LLM_MOCK_MODE=true"
        )

    @staticmethod
    def _as_chat_messages(
        messages: Sequence[ChatMessage | BaseMessage],
    ) -> list[ChatMessage]:
        converted: list[ChatMessage] = []
        for message in messages:
            if isinstance(message, BaseMessage):
                if message.type == "system":
                    role = "system"
                elif message.type == "ai":
                    role = "assistant"
                elif message.type == "tool":
                    role = "tool"
                else:
                    role = "user"
                converted.append({"role": role, "content": str(message.content)})
                continue
            converted.append(
                {
                    "role": message.get("role", "user"),
                    "content": message.get("content", ""),
                }
            )
        return converted

    @staticmethod
    def _to_langchain_messages(
        messages: Sequence[ChatMessage | BaseMessage],
    ) -> list[BaseMessage]:
        converted: list[BaseMessage] = []
        for message in messages:
            if isinstance(message, BaseMessage):
                converted.append(message)
                continue
            role = message.get("role", "user")
            content = message.get("content", "")
            if role == "system":
                converted.append(SystemMessage(content=content))
            elif role == "assistant":
                converted.append(AIMessage(content=content))
            else:
                converted.append(HumanMessage(content=content))
        return converted

    def _completion_payload(self, response: Any, *, latency_ms: int) -> CompletionResult:
        metadata = getattr(response, "response_metadata", None) or {}
        usage = {}
        if isinstance(metadata, dict):
            usage = metadata.get("token_usage") or metadata.get("usage") or {}
        usage_metadata = getattr(response, "usage_metadata", None) or {}
        prompt_tokens = usage.get("prompt_tokens") or usage_metadata.get("input_tokens") or 0
        completion_tokens = (
            usage.get("completion_tokens") or usage_metadata.get("output_tokens") or 0
        )
        total_tokens = usage.get("total_tokens") or (prompt_tokens + completion_tokens)
        model_name = None
        if isinstance(metadata, dict):
            model_name = metadata.get("model_name")

        content = response.content
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )

        return {
            "content": content or "",
            "model": model_name or self.config.llm_model,
            "latency_ms": latency_ms,
            "prompt_tokens": int(prompt_tokens or 0),
            "completion_tokens": int(completion_tokens or 0),
            "total_tokens": int(total_tokens or 0),
        }

    def _mock_embedding(self, text: str) -> list[float]:
        """Hashed bag-of-tokens so overlapping wording stays cosine-close."""
        dimensions = self.config.embedding_dimensions
        values = [0.0] * dimensions
        tokens = re.findall(r"[a-z0-9\u0600-\u06ff]+", text.lower())
        if not tokens:
            tokens = ["empty"]
        grams = tokens + [
            f"{left}_{right}" for left, right in zip(tokens, tokens[1:], strict=False)
        ]
        for gram in grams:
            digest = hashlib.sha256(gram.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            values[index] += sign
        norm = math.sqrt(sum(value * value for value in values)) or 1.0
        return [value / norm for value in values]

    def _mock_completion(self, messages: list[ChatMessage]) -> str:
        user_message = next(
            (message["content"] for message in reversed(messages) if message["role"] == "user"),
            "",
        )
        question = user_message
        if "Question:" in user_message:
            question = user_message.split("Question:", 1)[1].strip()
            question = question.split("\n", 1)[0].strip()
        combined = "\n".join(message.get("content", "") for message in messages)
        if "[1]" in combined and "No sources found." not in combined:
            source_block = ""
            if "Sources:" in combined:
                source_block = combined.split("Sources:", 1)[1]
                source_block = source_block.split("Question:", 1)[0].strip()
            elif "[1]" in combined:
                source_block = combined.split("[1]", 1)[1].strip()
            snippet = source_block[:400] if source_block else "the retrieved sources"
            return (
                f"Based on the provided sources: {snippet} [1]\n\n"
                f"(mock response for: {question[:120]})"
            )
        return "I don't have enough information in the current documents to answer that."
