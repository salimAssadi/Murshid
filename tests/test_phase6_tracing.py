"""Phase 6: tracing stays off without a key and metadata carries no secrets."""

from app.core.config import get_settings
from app.core.langgraph.graph import LangGraphAgent
from app.core.tracing import run_metadata, tracing_enabled


def test_tracing_stays_off_without_a_key(monkeypatch) -> None:
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    get_settings.cache_clear()
    try:
        assert tracing_enabled() is False
        metadata = run_metadata(
            thread_id="ws:1:user:2:conv:3",
            workspace_id=1,
            conversation_id=3,
            user_id=2,
            model="mock-llm",
        )
        assert metadata["thread_id"] == "ws:1:user:2:conv:3"
        assert metadata["workspace_id"] == 1
        assert metadata["conversation_id"] == 3
        assert metadata["user_id"] == 2
        assert metadata["model"] == "mock-llm"
        assert "api_key" not in metadata
        assert "email" not in metadata
    finally:
        get_settings.cache_clear()


def test_thread_config_includes_run_metadata() -> None:
    metadata = run_metadata(
        thread_id="ws:1:user:2:conv:3",
        workspace_id=1,
        conversation_id=3,
        user_id=2,
        model="mock-llm",
    )
    config = LangGraphAgent().thread_config("ws:1:user:2:conv:3", metadata)
    assert config["configurable"]["thread_id"] == "ws:1:user:2:conv:3"
    assert config["metadata"]["thread_id"] == "ws:1:user:2:conv:3"
    assert config["metadata"]["workspace_id"] == 1
