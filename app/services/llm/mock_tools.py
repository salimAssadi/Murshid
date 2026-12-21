"""Deterministic tool-calling double used only when mock mode is on.

This is a test and offline substitute for the provider. Product routing
does not consult these cues.
"""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage

from app.core.prompts.agent import CAPABILITY_MESSAGE_AR, CAPABILITY_MESSAGE_EN

_REMEMBER_RE = re.compile(r"remember that\s+(.+)$", re.IGNORECASE)
_ARABIC_RE = re.compile(r"[\u0600-\u06ff]")


def mock_tool_decision(messages: list[BaseMessage]) -> dict[str, Any]:
    question = _latest_human(messages)
    observations = _observations_since_human(messages)
    if observations:
        return _after_observations(question, observations)
    planned = _first_action(question)
    return planned


def _first_action(question: str) -> dict[str, Any]:
    lowered = question.lower()
    if _is_direct_turn(question, lowered):
        return {"type": "answer", "content": _direct_answer(question)}

    remember_match = _REMEMBER_RE.search(question.strip())
    if remember_match:
        return {
            "type": "tool",
            "name": "remember_fact",
            "arguments": {"fact": remember_match.group(1).strip().rstrip(".")},
        }
    if "remember" in lowered or "recall" in lowered:
        return {"type": "tool", "name": "recall_facts", "arguments": {}}
    if _wants_ticket_list(question, lowered):
        return {"type": "tool", "name": "list_tickets", "arguments": {}}
    if "ticket" in lowered:
        title = "Internal ticket"
        if " for " in lowered:
            title = question[lowered.index(" for ") + 5 :].strip().rstrip(".")
        return {
            "type": "tool",
            "name": "create_internal_ticket",
            "arguments": {"title": title, "body": question},
        }
    if _needs_search(lowered):
        return {"type": "tool", "name": "search_docs", "arguments": {"query": question}}
    if "summarize" in lowered or "summarise" in lowered:
        return {"type": "tool", "name": "summarize_conversation", "arguments": {}}
    return {"type": "tool", "name": "search_docs", "arguments": {"query": question}}


def _after_observations(question: str, observations: list[dict[str, Any]]) -> dict[str, Any]:
    lowered = question.lower()
    names = [str(item.get("name") or "") for item in observations]
    last = observations[-1]
    if (
        last.get("name") == "search_docs"
        and last.get("refused")
        and names.count("search_docs") < 2
    ):
        return {"type": "tool", "name": "search_docs", "arguments": {"query": question}}
    if _needs_search(lowered) and "search_docs" not in names:
        return {"type": "tool", "name": "search_docs", "arguments": {"query": question}}
    if ("summarize" in lowered or "summarise" in lowered) and "summarize_conversation" not in names:
        return {"type": "tool", "name": "summarize_conversation", "arguments": {}}
    if last.get("name") == "search_docs" and last.get("refused"):
        from app.services.knowledge_plane import REFUSAL_MESSAGE

        return {"type": "answer", "content": REFUSAL_MESSAGE}
    if any(item.get("rejected") for item in observations):
        return {
            "type": "answer",
            "content": "The sensitive action was rejected and was not executed.",
        }
    if last.get("name") == "search_docs" and not last.get("refused"):
        citations = last.get("citations") or []
        snippet = ""
        if citations and isinstance(citations[0], dict):
            snippet = str(citations[0].get("snippet") or "").strip()
        fact = snippet or str(last.get("content") or "the retrieved sources")
        marker_match = re.search(r"\[(\d+)\]", str(last.get("content") or ""))
        marker = marker_match.group(1) if marker_match else "1"
        return {"type": "answer", "content": f"{fact} [{marker}]"}
    parts = [str(item.get("content") or "") for item in observations if item.get("content")]
    if parts:
        return {"type": "answer", "content": "\n".join(parts)}
    from app.services.knowledge_plane import REFUSAL_MESSAGE

    return {"type": "answer", "content": REFUSAL_MESSAGE}


def _wants_ticket_list(question: str, lowered: str) -> bool:
    mentions_tickets = "ticket" in lowered or "تذكر" in question or "تذاكر" in question
    wants_list = any(
        marker in lowered or marker in question
        for marker in ("show all", "list", "اعرض", "جميع")
    )
    return mentions_tickets and wants_list


def _needs_search(lowered: str) -> bool:
    return "search_docs" in lowered or "document" in lowered or "vacation" in lowered or "policy" in lowered


def _is_direct_turn(question: str, lowered: str) -> bool:
    tokens = re.findall(r"[a-z0-9\u0600-\u06ff]+", lowered)
    greetings = {
        "hi",
        "hello",
        "hey",
        "thanks",
        "مرحبا",
        "اهلا",
        "أهلا",
        "السلام",
        "شكرا",
    }
    if tokens and len(tokens) <= 4 and all(token in greetings for token in tokens):
        return True
    capability_markers = (
        "تخصص",
        "تستطيع",
        "what can you",
        "who are you",
        "your capabilities",
    )
    return any(marker in lowered or marker in question for marker in capability_markers)


def _direct_answer(question: str) -> str:
    if _ARABIC_RE.search(question):
        return CAPABILITY_MESSAGE_AR
    return CAPABILITY_MESSAGE_EN


def _latest_human(messages: list[BaseMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def _observations_since_human(messages: list[BaseMessage]) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break
        if isinstance(message, ToolMessage):
            payload = _parse_tool_payload(message)
            collected.append(payload)
    collected.reverse()
    return collected


def _parse_tool_payload(message: ToolMessage) -> dict[str, Any]:
    raw = str(message.content)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        payload = {"content": raw}
    if not isinstance(payload, dict):
        payload = {"content": raw}
    payload.setdefault("name", message.name)
    return payload
