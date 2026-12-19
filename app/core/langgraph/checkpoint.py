"""Process-level LangGraph checkpointer.

Short-term memory lives here: one thread per conversation. Product
transcripts stay in the ``messages`` table for the UI. Long-term store
memory is a later runtime layer.
"""

from __future__ import annotations

import logging
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_checkpointer: BaseCheckpointSaver | None = None
_pool: ConnectionPool | None = None


def postgres_checkpoint_uri(database_url: str) -> str:
    """Convert a SQLAlchemy URL into a psycopg connection string."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def setup_checkpointer() -> BaseCheckpointSaver:
    """Create the process checkpointer and prepare durable storage."""
    global _checkpointer, _pool
    if _checkpointer is not None:
        return _checkpointer

    settings = get_settings()
    backend = settings.agent_checkpoint_backend.strip().lower()
    if backend == "memory":
        _checkpointer = InMemorySaver()
        logger.info("Agent Runtime checkpointer: memory")
        return _checkpointer

    if backend != "postgres":
        raise RuntimeError(
            "AGENT_CHECKPOINT_BACKEND must be 'postgres' or 'memory'."
        )

    from langgraph.checkpoint.postgres import PostgresSaver

    _pool = ConnectionPool(
        conninfo=postgres_checkpoint_uri(settings.database_url),
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=10,
        open=True,
    )
    saver = PostgresSaver(_pool)
    saver.setup()
    _checkpointer = saver
    logger.info("Agent Runtime checkpointer: postgres")
    return _checkpointer


def get_checkpointer() -> BaseCheckpointSaver:
    """Return the initialized checkpointer, creating it on first use."""
    if _checkpointer is None:
        return setup_checkpointer()
    return _checkpointer


def close_checkpointer() -> None:
    """Release pool resources on process shutdown."""
    global _checkpointer, _pool
    _checkpointer = None
    if _pool is not None:
        _pool.close()
        _pool = None


def reset_checkpointer_for_tests() -> None:
    """Drop cached saver state between tests."""
    close_checkpointer()


def checkpoint_debug_info() -> dict[str, Any]:
    """Small helper for health-style diagnostics."""
    settings = get_settings()
    return {
        "backend": settings.agent_checkpoint_backend,
        "ready": _checkpointer is not None,
    }
