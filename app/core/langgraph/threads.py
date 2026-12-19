"""Stable LangGraph thread identifiers for Murshid conversations."""

from __future__ import annotations


def conversation_thread_id(
    *,
    workspace_id: int,
    user_id: int,
    conversation_id: int,
) -> str:
    """Return a checkpoint thread id scoped to tenant, user, and conversation.

    PostgresSaver stores ``thread_id`` in a bounded column. This format stays
    well under 255 characters for integer primary keys.
    """
    return f"ws:{workspace_id}:user:{user_id}:conv:{conversation_id}"
