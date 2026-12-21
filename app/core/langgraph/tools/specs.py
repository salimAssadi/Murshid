"""Model-visible contracts for workspace tools."""

from __future__ import annotations

from typing import Any

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": (
                "Search this workspace's documents through the Knowledge Plane. "
                "Call this before answering any question about policies, files, or workspace content."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Standalone search query for the workspace documents.",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_document_chunk",
            "description": "Read one document chunk from this workspace by chunk id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "chunk_id": {"type": "integer", "description": "Chunk id returned by search_docs."}
                },
                "required": ["chunk_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember_fact",
            "description": "Save a user preference or fact for later conversations in this workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string", "description": "Fact to remember."},
                    "key": {"type": "string", "description": "Optional stable key."},
                },
                "required": ["fact"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_facts",
            "description": "Recall facts saved earlier for this user in this workspace.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_conversation",
            "description": "Summarize the current conversation.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tickets",
            "description": "List internal tickets in this workspace. Call this when the user asks to see tickets.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_internal_ticket",
            "description": (
                "Create an internal ticket. This sensitive action pauses until the user approves it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["title"],
            },
        },
    },
]

TOOL_NAMES = [item["function"]["name"] for item in TOOL_SPECS]
