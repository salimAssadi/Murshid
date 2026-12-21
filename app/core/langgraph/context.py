"""Request-scoped dependencies injected into graph nodes.

Keep serializable conversation data in graph state. Keep live objects
(LLM client, repositories, tenant ids) in runtime context so checkpoints
stay durable and nodes stay free of process globals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.repositories.chunk_repository import ChunkRepository
from app.services.llm.service import LLMClient


@dataclass(frozen=True, slots=True)
class RagRuntimeContext:
    """Identity and collaborators for one agent graph run."""

    workspace_id: int
    user_id: int
    conversation_id: int
    top_k: int
    llm: LLMClient
    chunks: ChunkRepository
    knowledge: Any
    workspaces: Any = None
    conversations: Any = None
    tickets: Any = None
    approvals: Any = None
    audit: Any = None
