"""Conversational agent nodes: model turn and authorized tool execution."""

from __future__ import annotations

import json
import logging
from typing import Any, Literal
from uuid import uuid4

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langgraph.runtime import Runtime

from app.core.config import get_settings
from app.core.langgraph.agent.state import AgentState
from app.core.langgraph.citations import strip_invalid_citation_markers
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.tools.registry import execute_tool
from app.core.langgraph.tools.specs import TOOL_SPECS
from app.core.prompts.agent import (
    AGENT_SYSTEM_PROMPT,
    CLOSE_WITH_EVIDENCE_PROMPT,
    STEP_LIMIT_MESSAGE,
    STEP_LIMIT_MESSAGE_AR,
)

logger = logging.getLogger(__name__)


def agent_model(state: AgentState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    settings = get_settings()
    step_count = int(state.get("step_count") or 0)
    observations = list(state.get("observations") or [])
    decision = runtime.context.llm.complete_with_tools(
        messages=[SystemMessage(content=AGENT_SYSTEM_PROMPT), *(state.get("messages") or [])],
        tools=TOOL_SPECS,
    )
    if decision["type"] == "answer":
        return _answer_update(state, decision, observations)

    if step_count >= settings.agent_max_steps:
        if observations:
            closing = _close_from_evidence(state, runtime, observations)
            if str(closing.get("content") or "").strip():
                return _answer_update(state, closing, observations)
        limit_message = _step_limit_message(state)
        return {
            "route": "agent",
            "step_limit_reached": True,
            "pending_tool": None,
            "decision": "step_limit",
            "completion": _completion(limit_message, model="agent"),
            "messages": [AIMessage(content=limit_message)],
        }

    call_id = str(decision.get("call_id") or f"call_{uuid4().hex[:10]}")
    name = str(decision.get("name") or "")
    arguments = decision.get("arguments") if isinstance(decision.get("arguments"), dict) else {}
    return {
        "route": "agent",
        "pending_tool": {"name": name, "arguments": arguments, "call_id": call_id},
        "messages": [
            AIMessage(
                content="",
                tool_calls=[{"name": name, "args": arguments, "id": call_id, "type": "tool_call"}],
            )
        ],
    }


def after_model(state: AgentState) -> Literal["agent_tools", "__end__"]:
    if state.get("pending_tool"):
        return "agent_tools"
    return "__end__"


def agent_tools(state: AgentState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    pending = state.get("pending_tool") or {}
    name = str(pending.get("name") or "")
    arguments = dict(pending.get("arguments") or {})
    call_id = str(pending.get("call_id") or f"call_{uuid4().hex[:10]}")
    prior_observations = list(state.get("observations") or [])
    result = execute_tool(
        name=name,
        arguments=arguments,
        runtime=runtime,
        conversation_messages=list(state.get("messages") or []),
        citation_start=len(_citations_from_observations(prior_observations)) + 1,
    )
    trace = list(state.get("tool_trace") or [])
    observations = list(state.get("observations") or [])
    entry = {
        "name": name,
        "arguments": arguments,
        "workspace_id": runtime.context.workspace_id,
        "ok": result.get("ok", True),
        "content": result.get("content"),
    }
    trace.append(entry)
    observations.append(result)
    update: dict[str, Any] = {
        "route": "agent",
        "tool_trace": trace,
        "observations": observations,
        "step_count": int(state.get("step_count") or 0) + 1,
        "pending_tool": None,
        "citations": result.get("citations") or [],
        "messages": [
            ToolMessage(
                content=json.dumps(result, default=str),
                tool_call_id=call_id,
                name=name,
            )
        ],
    }
    if result.get("retrieval_trace"):
        update["retrieval_trace"] = result["retrieval_trace"]
        update["refused"] = bool(result.get("refused"))
    return update


def _answer_update(
    state: AgentState,
    decision: dict[str, Any],
    observations: list[dict[str, Any]],
) -> dict[str, Any]:
    last_search = _last_search(observations)
    refused = _document_refusal_stands(observations)
    citations = [] if refused else _citations_from_observations(observations)
    content = _refusal_message(state) if refused else str(decision.get("content") or "")
    if not refused:
        content = strip_invalid_citation_markers(content, len(citations))
    retrieval_trace = None
    if last_search:
        retrieval_trace = last_search.get("retrieval_trace") or state.get("retrieval_trace")
    return {
        "route": "agent",
        "pending_tool": None,
        "citations": citations,
        "refused": refused,
        "decision": "refuse" if refused else "answer",
        "retrieval_trace": retrieval_trace,
        "completion": {
            "content": content,
            "model": str(decision.get("model") or "agent"),
            "latency_ms": int(decision.get("latency_ms") or 0),
            "prompt_tokens": int(decision.get("prompt_tokens") or 0),
            "completion_tokens": int(decision.get("completion_tokens") or 0),
            "total_tokens": int(decision.get("total_tokens") or 0),
        },
        "messages": [AIMessage(content=content)],
    }


def _close_from_evidence(
    state: AgentState,
    runtime: Runtime[RagRuntimeContext],
    observations: list[dict[str, Any]],
) -> dict[str, Any]:
    try:
        closing = runtime.context.llm.complete(
            messages=[
                SystemMessage(content=f"{AGENT_SYSTEM_PROMPT} {CLOSE_WITH_EVIDENCE_PROMPT}"),
                *(state.get("messages") or []),
            ]
        )
    except Exception:
        logger.exception("Closing answer from retrieved evidence failed")
        closing = _completion("", model="agent")
    if str(closing.get("content") or "").strip():
        return closing
    evidence = _evidence_text(observations)
    if not evidence:
        return closing
    return {**closing, "content": evidence, "model": str(closing.get("model") or "agent")}


def _evidence_text(observations: list[dict[str, Any]]) -> str:
    parts = [
        str(item.get("content") or "").strip()
        for item in observations
        if str(item.get("content") or "").strip() and not item.get("refused")
    ]
    return "\n\n".join(parts)


def _document_refusal_stands(observations: list[dict[str, Any]]) -> bool:
    last_search_index = None
    for index, item in enumerate(observations):
        if item.get("name") == "search_docs" or "retrieval_trace" in item:
            last_search_index = index
    if last_search_index is None or not observations[last_search_index].get("refused"):
        return False
    later = observations[last_search_index + 1 :]
    return not any(
        item.get("name") != "search_docs" and item.get("ok", True) for item in later
    )


def _step_limit_message(state: AgentState) -> str:
    return STEP_LIMIT_MESSAGE_AR if _latest_user_is_arabic(state) else STEP_LIMIT_MESSAGE


def _refusal_message(state: AgentState) -> str:
    from app.services.knowledge_plane import REFUSAL_MESSAGE

    if _latest_user_is_arabic(state):
        return "لا توجد معلومات كافية في مستندات مساحة العمل الحالية للإجابة عن ذلك."
    return REFUSAL_MESSAGE


def _latest_user_is_arabic(state: AgentState) -> bool:
    for message in reversed(state.get("messages") or []):
        content = str(getattr(message, "content", "") or "")
        if content and message.__class__.__name__ == "HumanMessage":
            return any("\u0600" <= char <= "\u06ff" for char in content)
    return False


def _last_search(observations: list[dict[str, Any]]) -> dict[str, Any] | None:
    for item in reversed(observations):
        if item.get("name") == "search_docs" or "retrieval_trace" in item:
            return item
    return None


def _citations_from_observations(observations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    for item in observations:
        if item.get("refused"):
            continue
        for citation in item.get("citations") or []:
            citations.append(citation)
    return citations


def _completion(content: str, *, model: str) -> dict[str, Any]:
    return {
        "content": content,
        "model": model,
        "latency_ms": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
    }
