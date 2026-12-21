"""Process-level LangGraph Store.

Long-term memory lives here: facts that survive across conversations for
one workspace + user. Thread checkpoints stay in the checkpointer. Product
transcripts stay in the ``messages`` table.
"""

from __future__ import annotations

import logging
from typing import Any

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import get_settings
from app.core.langgraph.checkpoint import postgres_checkpoint_uri

logger = logging.getLogger(__name__)

_store: BaseStore | None = None
_pool: ConnectionPool | None = None


def memory_namespace(*, workspace_id: int, user_id: int) -> tuple[str, str, str, str]:
    """Return the Store namespace scoped to one member of one workspace."""
    return ("ws", str(workspace_id), "user", str(user_id))


def setup_store() -> BaseStore:
    """Create the process Store and prepare durable tables when needed."""
    global _store, _pool
    if _store is not None:
        return _store

    settings = get_settings()
    backend = settings.agent_store_backend.strip().lower()
    if backend == "memory":
        _store = InMemoryStore()
        logger.info("Agent Runtime store: memory")
        return _store

    if backend != "postgres":
        raise RuntimeError("AGENT_STORE_BACKEND must be 'postgres' or 'memory'.")

    from langgraph.store.postgres import PostgresStore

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
    store = PostgresStore(_pool)
    store.setup()
    _store = store
    logger.info("Agent Runtime store: postgres")
    return _store


def get_store() -> BaseStore:
    """Return the initialized Store, creating it on first use."""
    if _store is None:
        return setup_store()
    return _store


def close_store() -> None:
    """Release pool resources on process shutdown."""
    global _store, _pool
    _store = None
    if _pool is not None:
        _pool.close()
        _pool = None


def reset_store_for_tests() -> None:
    """Drop cached Store state between tests."""
    close_store()


def store_debug_info() -> dict[str, Any]:
    settings = get_settings()
    return {
        "backend": settings.agent_store_backend,
        "ready": _store is not None,
    }
