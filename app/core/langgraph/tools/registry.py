"""Workspace-authorized tools used by the agent loop and MCP.

Prompt text never grants access. Each tool re-checks membership and
scopes every read or write to the runtime workspace and user.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from langgraph.runtime import Runtime
from langgraph.types import interrupt

from langchain_core.messages import AnyMessage

from app.core.exceptions import ForbiddenError, ValidationAppError
from app.core.langgraph.citations import format_numbered_sources
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.store import memory_namespace
from app.core.langgraph.tools.specs import TOOL_NAMES
from app.schemas.chat import CitationResponse

SENSITIVE_TOOLS = frozenset({"create_internal_ticket"})


def require_membership(runtime: Runtime[RagRuntimeContext]) -> None:
    """Reject the call if the actor is no longer a workspace member."""
    context = runtime.context
    workspaces = context.workspaces
    if workspaces is None:
        raise ForbiddenError("Workspace authorization is unavailable")
    membership = workspaces.get_membership(context.workspace_id, context.user_id)
    if membership is None:
        raise ForbiddenError("You are not a member of this workspace")


def execute_tool(
    *,
    name: str,
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    approved: bool = False,
    approval_id: int | None = None,
    conversation_messages: list[AnyMessage] | None = None,
    citation_start: int = 1,
) -> dict[str, Any]:
    """Run one named tool after membership is re-checked."""
    require_membership(runtime)
    handlers = {
        "search_docs": search_docs,
        "get_document_chunk": get_document_chunk,
        "remember_fact": remember_fact,
        "recall_facts": recall_facts,
        "summarize_conversation": summarize_conversation,
        "list_tickets": list_tickets,
        "create_internal_ticket": create_internal_ticket,
    }
    handler = handlers.get(name)
    if handler is None or name not in TOOL_NAMES:
        raise ForbiddenError(f"Unknown tool '{name}'")
    _validate_arguments(name, arguments)
    if name in SENSITIVE_TOOLS and not approved:
        decision = interrupt(
            {
                "tool_name": name,
                "arguments": arguments,
                "workspace_id": runtime.context.workspace_id,
            }
        )
        approved = _decision_approved(decision)
        if isinstance(decision, dict) and decision.get("approval_id") is not None:
            approval_id = int(decision["approval_id"])
        if not approved:
            result = {
                "ok": False,
                "rejected": True,
                "name": name,
                "content": "The sensitive action was rejected and was not executed.",
            }
            _audit(runtime, name, arguments, result, status="rejected")
            return result
    if name == "search_docs":
        result = search_docs(
            arguments,
            runtime,
            approval_id=approval_id,
            conversation_messages=conversation_messages,
            start_index=citation_start,
        )
    else:
        result = handler(arguments, runtime, approval_id=approval_id)
    result["name"] = name
    _audit(runtime, name, arguments, result, status="ok" if result.get("ok", True) else "error")
    return result


def search_docs(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
    conversation_messages: list[AnyMessage] | None = None,
    start_index: int = 1,
) -> dict[str, Any]:
    del approval_id
    context = runtime.context
    query = str(arguments.get("query") or "").strip()
    result = context.knowledge.retrieve(
        workspace_id=context.workspace_id,
        question=query,
        messages=conversation_messages or [],
        top_k=context.top_k,
        llm=context.llm,
    )
    citations = [
        CitationResponse(
            chunk_id=item.chunk_id,
            document_id=item.document_id,
            filename=item.filename,
            page_number=item.page_number,
            snippet=item.snippet,
            score=item.rerank_score,
            dense_score=item.dense_score,
            sparse_score=item.sparse_score,
        ).model_dump()
        for item in result.evidence
    ]
    if result.refused:
        from app.services.knowledge_plane import REFUSAL_MESSAGE

        content = REFUSAL_MESSAGE
        citations = []
    elif citations:
        numbered_sources = [
            {**citation, "content": item.content}
            for citation, item in zip(citations, result.evidence, strict=True)
        ]
        content = format_numbered_sources(numbered_sources, start=start_index)
    else:
        content = "No matching documents in this workspace."
    return {
        "ok": True,
        "query": query,
        "refused": result.refused,
        "citations": citations,
        "retrieval_trace": result.trace(),
        "content": content,
        "workspace_id": context.workspace_id,
    }


def get_document_chunk(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    del approval_id
    context = runtime.context
    chunk_id = int(arguments.get("chunk_id") or 0)
    chunk = context.chunks.get_in_workspace(
        workspace_id=context.workspace_id,
        chunk_id=chunk_id,
    )
    if chunk is None:
        return {
            "ok": False,
            "content": "Chunk not found in this workspace.",
            "workspace_id": context.workspace_id,
        }
    filename = chunk.document.filename if chunk.document else "unknown"
    return {
        "ok": True,
        "chunk_id": chunk.id,
        "filename": filename,
        "content": chunk.content,
        "workspace_id": context.workspace_id,
    }


def remember_fact(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    del approval_id
    store = runtime.store
    if store is None:
        raise ForbiddenError("Long-term store is unavailable")
    context = runtime.context
    fact = str(arguments.get("fact") or "").strip()
    key = str(arguments.get("key") or f"fact-{uuid4().hex[:10]}")
    store.put(
        memory_namespace(workspace_id=context.workspace_id, user_id=context.user_id),
        key,
        {
            "fact": fact,
            "workspace_id": context.workspace_id,
            "user_id": context.user_id,
        },
    )
    return {
        "ok": True,
        "key": key,
        "fact": fact,
        "content": f"Saved preference: {fact}",
        "workspace_id": context.workspace_id,
    }


def recall_facts(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    del arguments, approval_id
    store = runtime.store
    if store is None:
        raise ForbiddenError("Long-term store is unavailable")
    context = runtime.context
    items = store.search(
        memory_namespace(workspace_id=context.workspace_id, user_id=context.user_id)
    )
    facts = [
        str(item.value.get("fact"))
        for item in items
        if isinstance(item.value, dict) and item.value.get("fact")
    ]
    content = "; ".join(facts) if facts else "I do not have saved facts for you in this workspace."
    return {
        "ok": True,
        "facts": facts,
        "content": content,
        "workspace_id": context.workspace_id,
    }


def summarize_conversation(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    del arguments, approval_id
    context = runtime.context
    conversations = context.conversations
    if conversations is None:
        raise ForbiddenError("Conversation store is unavailable")
    rows = conversations.list_messages(context.conversation_id)
    lines = [f"{row.role}: {row.content}" for row in rows[-12:]]
    summary = " | ".join(lines) if lines else "The conversation is empty."
    if not context.llm.config.mock_mode and lines:
        completion = context.llm.complete(
            messages=[
                {
                    "role": "system",
                    "content": "Summarize the conversation in 4 sentences. Keep facts only.",
                },
                {"role": "user", "content": "\n".join(lines)},
            ]
        )
        summary = completion["content"]
    return {
        "ok": True,
        "content": summary,
        "workspace_id": context.workspace_id,
    }


def list_tickets(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    del arguments, approval_id
    context = runtime.context
    tickets = context.tickets
    if tickets is None:
        raise ForbiddenError("Ticket store is unavailable")
    rows = tickets.list_tickets(workspace_id=context.workspace_id)
    items = [
        {"id": row.id, "title": row.title, "status": row.status}
        for row in rows
    ]
    if not items:
        content = "There are no internal tickets in this workspace."
    else:
        content = "\n".join(
            f"- {item['title']} ({item['status']})" for item in items
        )
    return {
        "ok": True,
        "tickets": items,
        "content": content,
        "workspace_id": context.workspace_id,
    }


def create_internal_ticket(
    arguments: dict[str, Any],
    runtime: Runtime[RagRuntimeContext],
    *,
    approval_id: int | None = None,
) -> dict[str, Any]:
    context = runtime.context
    tickets = context.tickets
    if tickets is None:
        raise ForbiddenError("Ticket store is unavailable")
    title = str(arguments.get("title") or "Internal ticket").strip()
    body = str(arguments.get("body") or title).strip()
    ticket = tickets.create_ticket(
        workspace_id=context.workspace_id,
        user_id=context.user_id,
        conversation_id=context.conversation_id,
        approval_id=approval_id,
        title=title,
        body=body,
    )
    return {
        "ok": True,
        "ticket_id": ticket.id,
        "title": ticket.title,
        "content": f"Created internal ticket: {ticket.title}",
        "workspace_id": context.workspace_id,
    }


def _validate_arguments(name: str, arguments: dict[str, Any]) -> None:
    required = {
        "search_docs": ("query",),
        "get_document_chunk": ("chunk_id",),
        "remember_fact": ("fact",),
        "create_internal_ticket": ("title",),
    }
    for field in required.get(name, ()):
        value = arguments.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationAppError(f"Tool '{name}' requires '{field}'")


def _decision_approved(decision: Any) -> bool:
    if decision is True:
        return True
    if isinstance(decision, dict):
        return bool(decision.get("approved"))
    return False


def _audit(
    runtime: Runtime[RagRuntimeContext],
    name: str,
    arguments: dict[str, Any],
    result: dict[str, Any],
    *,
    status: str,
) -> None:
    audit = runtime.context.audit
    if audit is None:
        return
    audit.add_audit(
        workspace_id=runtime.context.workspace_id,
        user_id=runtime.context.user_id,
        conversation_id=runtime.context.conversation_id,
        tool_name=name,
        arguments=arguments,
        result={"content": result.get("content"), "ok": result.get("ok", True)},
        status=status,
    )
