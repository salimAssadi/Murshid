"""LangSmith tracing gate and stable run metadata.

Tracing is optional. A missing key keeps export off so a chat request never
fails because observability is unconfigured. Metadata carries tenant ids only.
"""

from __future__ import annotations

import os

from app.core.config import get_settings


def tracing_enabled() -> bool:
    settings = get_settings()
    return bool(settings.langsmith_tracing and (settings.langsmith_api_key or "").strip())


def run_metadata(
    *,
    thread_id: str,
    workspace_id: int,
    conversation_id: int,
    user_id: int,
    model: str,
) -> dict[str, str | int]:
    settings = get_settings()
    return {
        "thread_id": thread_id,
        "workspace_id": workspace_id,
        "conversation_id": conversation_id,
        "user_id": user_id,
        "model": model,
        "app_env": settings.app_env,
    }


def configure_tracing() -> None:
    """Align process env with the tracing gate before LangGraph runs."""
    settings = get_settings()
    if not tracing_enabled():
        os.environ["LANGSMITH_TRACING"] = "false"
        return
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key or ""
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    if settings.langsmith_endpoint:
        os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
