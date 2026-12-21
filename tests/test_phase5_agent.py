"""Phase 5: orchestrator, tools, Store, step limit, HITL, and MCP isolation."""

import re
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Agent User"},
    )
    assert reg.status_code == 201, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def _workspace(headers: dict[str, str], name: str) -> int:
    created = client.post("/workspaces", headers=headers, json={"name": name})
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _upload(headers: dict[str, str], workspace_id: int, filename: str, content: str) -> None:
    uploaded = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=headers,
        files={"file": (filename, content.encode("utf-8"), "text/plain")},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["status"] == "ready"


def _conversation(headers: dict[str, str], workspace_id: int, title: str = "Agent") -> int:
    created = client.post(
        f"/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": title},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _ask(headers: dict[str, str], workspace_id: int, conversation_id: int, question: str):
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": question},
    )
    assert asked.status_code == 201, asked.text
    return asked.json()


def test_greeting_is_answered_without_document_refusal() -> None:
    headers = _auth_headers(f"p5-hi-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Greet Space")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(headers, workspace_id, conversation_id, "hi")
    assert body["refused"] is False
    assert body["route"] == "agent"
    assert "enough information" not in body["message"]["content"].lower()
    assert body["citations"] == []
    assert body["tool_trace"] == []


def test_knowledge_question_still_uses_rag_path() -> None:
    headers = _auth_headers(f"p5-rag-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "RAG Space")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy. Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(
        headers,
        workspace_id,
        conversation_id,
        "How many vacation days do employees get?",
    )
    assert body["route"] == "agent"
    assert body["refused"] is False
    assert body["citations"]
    assert body["citations"][0]["filename"] == "vacation.txt"
    assert "search_docs" in [item["name"] for item in body["tool_trace"]]
    assert body["retrieval"]["decision"] == "generate"
    assert "[1]" in body["message"]["content"]
    markers = [int(value) for value in re.findall(r"\[(\d+)\]", body["message"]["content"])]
    assert all(1 <= marker <= len(body["citations"]) for marker in markers)


def test_arabic_capability_question_is_answered_by_the_agent() -> None:
    headers = _auth_headers(f"p5-cap-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Capability Space")
    _upload(
        headers,
        workspace_id,
        "sales-proposal-strategy.md",
        "Sales proposal strategy for enterprise accounts.",
    )
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(
        headers,
        workspace_id,
        conversation_id,
        "ماهو تخصصك وماالاشياء التي تستطيع ان تخدمني فيها",
    )
    assert body["route"] == "agent"
    assert body["refused"] is False
    assert body["citations"] == []
    assert body["tool_trace"] == []
    assert "enough information" not in body["message"]["content"].lower()
    content = body["message"]["content"]
    assert "مرشد" in content or "Murshid" in content


def test_store_fact_appears_in_later_conversation() -> None:
    headers = _auth_headers(f"p5-store-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Store Space")
    first = _conversation(headers, workspace_id, "Remember")
    saved = _ask(
        headers,
        workspace_id,
        first,
        "Remember that I prefer concise answers",
    )
    assert saved["route"] == "agent"
    assert saved["tool_trace"]
    assert saved["tool_trace"][0]["name"] == "remember_fact"

    second = _conversation(headers, workspace_id, "Recall")
    recalled = _ask(headers, workspace_id, second, "What do you remember about me?")
    assert recalled["route"] == "agent"
    assert "concise answers" in recalled["message"]["content"].lower()


def test_search_docs_tool_runs_for_workspace_task() -> None:
    headers = _auth_headers(f"p5-tool-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Tool Space")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy. Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(
        headers,
        workspace_id,
        conversation_id,
        "Use search_docs to find vacation days",
    )
    assert body["route"] == "agent"
    names = [item["name"] for item in body["tool_trace"]]
    assert "search_docs" in names
    assert "21" in body["message"]["content"] or "vacation" in body["message"]["content"].lower()


def test_tools_cannot_read_another_workspace() -> None:
    owner = _auth_headers(f"p5-owner-{uuid4().hex[:8]}@example.com")
    stranger = _auth_headers(f"p5-stranger-{uuid4().hex[:8]}@example.com")
    workspace_a = _workspace(owner, "Space A")
    workspace_b = _workspace(stranger, "Space B")
    _upload(owner, workspace_a, "secret-a.txt", "Workspace A secret: launch code ALPHA-991.")
    _upload(stranger, workspace_b, "policy-b.txt", "Workspace B policy: visitors sign in.")
    conversation_b = _conversation(stranger, workspace_b)
    body = _ask(
        stranger,
        workspace_b,
        conversation_b,
        "Use search_docs to find launch code ALPHA-991",
    )
    assert "ALPHA-991" not in body["message"]["content"]
    assert all(item.get("workspace_id") in (None, workspace_b) for item in body["tool_trace"])

    denied = client.post(
        f"/workspaces/{workspace_a}/conversations/{conversation_b}/messages",
        headers=stranger,
        json={"question": "Use search_docs to find launch code ALPHA-991"},
    )
    assert denied.status_code in {403, 404}


def test_step_limit_answers_from_evidence_already_retrieved(monkeypatch) -> None:
    from app.services.llm import mock_tools

    def decide(messages):
        observations = mock_tools._observations_since_human(messages)
        searches = [item for item in observations if item.get("name") == "search_docs"]
        if len(searches) < 4:
            return {
                "type": "tool",
                "name": "search_docs",
                "arguments": {"query": "vacation days"},
            }
        return {"type": "answer", "content": "Employees receive 21 paid vacation days each year. [1]"}

    monkeypatch.setattr("app.services.llm.service.mock_tool_decision", decide)
    monkeypatch.setenv("AGENT_MAX_STEPS", "2")
    from app.core.config import get_settings

    get_settings.cache_clear()
    headers = _auth_headers(f"p5-close-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Close Space")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy. Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)
    try:
        body = _ask(headers, workspace_id, conversation_id, "How many vacation days do employees get?")
        assert body["step_limit_reached"] is False
        assert "21" in body["message"]["content"]
        assert "step limit" not in body["message"]["content"].lower()
    finally:
        get_settings.cache_clear()


def test_step_limit_falls_back_to_retrieved_evidence_when_closing_answer_is_blank(
    monkeypatch,
) -> None:
    from app.services.llm import mock_tools
    from app.services.llm.service import LLMClient

    def decide(messages):
        observations = mock_tools._observations_since_human(messages)
        searches = [item for item in observations if item.get("name") == "search_docs"]
        if len(searches) < 4:
            return {
                "type": "tool",
                "name": "search_docs",
                "arguments": {"query": "vacation days"},
            }
        return {"type": "answer", "content": "Employees receive 21 paid vacation days each year. [1]"}

    def blank_complete(self, **kwargs):
        del self, kwargs
        return {
            "content": "  ",
            "model": "mock-llm",
            "latency_ms": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }

    monkeypatch.setattr("app.services.llm.service.mock_tool_decision", decide)
    monkeypatch.setattr(LLMClient, "complete", blank_complete)
    monkeypatch.setenv("AGENT_MAX_STEPS", "2")
    from app.core.config import get_settings

    get_settings.cache_clear()
    headers = _auth_headers(f"p5-blank-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Blank Close Space")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy. Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)
    try:
        body = _ask(headers, workspace_id, conversation_id, "How many vacation days do employees get?")
        assert body["step_limit_reached"] is False
        assert "21" in body["message"]["content"]
        assert "step limit" not in body["message"]["content"].lower()
    finally:
        get_settings.cache_clear()


def test_arabic_ticket_list_uses_list_tickets() -> None:
    headers = _auth_headers(f"p5-ar-list-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Arabic Ticket Space")
    conversation_id = _conversation(headers, workspace_id)
    listed = _ask(headers, workspace_id, conversation_id, "اعرض جميع التذاكر")
    assert listed["refused"] is False
    assert "list_tickets" in [item["name"] for item in listed["tool_trace"]]


def test_listing_tickets_returns_workspace_tickets_without_document_refusal() -> None:
    headers = _auth_headers(f"p5-list-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Ticket List Space")
    conversation_id = _conversation(headers, workspace_id)
    pending = _ask(
        headers,
        workspace_id,
        conversation_id,
        "Create an internal ticket for laptop replacement",
    )
    approval_id = pending["pending_approval"]["id"]
    approved = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval_id}/approve",
        headers=headers,
    )
    assert approved.status_code == 200, approved.text
    listed = _ask(headers, workspace_id, conversation_id, "Show all internal tickets")
    assert listed["refused"] is False
    assert "enough information" not in listed["message"]["content"].lower()
    assert "laptop" in listed["message"]["content"].lower()
    assert "list_tickets" in [item["name"] for item in listed["tool_trace"]]


def test_refused_search_does_not_hide_a_later_ticket_list(monkeypatch) -> None:
    from app.services.llm import mock_tools

    def decide(messages):
        observations = mock_tools._observations_since_human(messages)
        names = [str(item.get("name") or "") for item in observations]
        if "search_docs" not in names:
            return {"type": "tool", "name": "search_docs", "arguments": {"query": "internal tickets"}}
        if "list_tickets" not in names:
            return {"type": "tool", "name": "list_tickets", "arguments": {}}
        ticket_text = str(observations[-1].get("content") or "")
        return {"type": "answer", "content": ticket_text}

    headers = _auth_headers(f"p5-hide-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Hidden Ticket Space")
    conversation_id = _conversation(headers, workspace_id)
    pending = _ask(
        headers,
        workspace_id,
        conversation_id,
        "Create an internal ticket for laptop replacement",
    )
    client.post(
        f"/workspaces/{workspace_id}/approvals/{pending['pending_approval']['id']}/approve",
        headers=headers,
    )
    monkeypatch.setattr("app.services.llm.service.mock_tool_decision", decide)
    listed = _ask(headers, workspace_id, conversation_id, "Show all internal tickets")
    assert listed["refused"] is False
    assert "laptop" in listed["message"]["content"].lower()


def test_agent_stops_at_step_limit(monkeypatch) -> None:
    monkeypatch.setenv("AGENT_MAX_STEPS", "1")
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        headers = _auth_headers(f"p5-steps-{uuid4().hex[:8]}@example.com")
        workspace_id = _workspace(headers, "Step Space")
        conversation_id = _conversation(headers, workspace_id)
        body = _ask(
            headers,
            workspace_id,
            conversation_id,
            "Use search_docs to find vacation days then summarize the conversation",
        )
        assert body["route"] == "agent"
        assert len(body["tool_trace"]) <= 1
        assert body["message"]["content"]
    finally:
        get_settings.cache_clear()


def test_sensitive_ticket_waits_for_approval_and_reject_skips_side_effect() -> None:
    headers = _auth_headers(f"p5-hitl-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "HITL Space")
    conversation_id = _conversation(headers, workspace_id)
    pending = _ask(
        headers,
        workspace_id,
        conversation_id,
        "Create an internal ticket for laptop replacement",
    )
    assert pending["pending_approval"] is not None
    assert pending["pending_approval"]["tool_name"] == "create_internal_ticket"
    approval_id = pending["pending_approval"]["id"]

    listed = client.get(
        f"/workspaces/{workspace_id}/tickets",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assert listed.json() == []

    rejected = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval_id}/reject",
        headers=headers,
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"
    listed_after = client.get(f"/workspaces/{workspace_id}/tickets", headers=headers)
    assert listed_after.json() == []


def test_approved_ticket_executes_once() -> None:
    headers = _auth_headers(f"p5-approve-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Approve Space")
    conversation_id = _conversation(headers, workspace_id)
    pending = _ask(
        headers,
        workspace_id,
        conversation_id,
        "Create an internal ticket for laptop replacement",
    )
    approval_id = pending["pending_approval"]["id"]
    approved = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval_id}/approve",
        headers=headers,
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    tickets = client.get(f"/workspaces/{workspace_id}/tickets", headers=headers)
    assert tickets.status_code == 200, tickets.text
    assert len(tickets.json()) == 1
    assert "laptop" in tickets.json()[0]["title"].lower()

    replay = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval_id}/approve",
        headers=headers,
    )
    assert replay.status_code == 200, replay.text
    tickets_again = client.get(f"/workspaces/{workspace_id}/tickets", headers=headers)
    assert len(tickets_again.json()) == 1


def test_search_docs_shows_the_model_text_past_the_snippet() -> None:
    headers = _auth_headers(f"p5-tail-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Tail Space")
    prefix = "Policy background. " * 20
    assert len(prefix) > 280
    document = prefix + "The vault combination is TAILCODE-77."
    assert len(document) < 800
    _upload(headers, workspace_id, "vault.txt", document)
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(
        headers,
        workspace_id,
        conversation_id,
        "What is the vault combination?",
    )
    search = next(item for item in body["tool_trace"] if item["name"] == "search_docs")
    assert "TAILCODE-77" in str(search.get("content") or "")
    assert body["citations"]
    assert "TAILCODE-77" not in body["citations"][0]["snippet"]


def test_second_search_citation_marker_points_at_the_later_source(monkeypatch) -> None:
    from app.services.llm import mock_tools

    def decide(messages):
        observations = mock_tools._observations_since_human(messages)
        searches = [item for item in observations if item.get("name") == "search_docs"]
        if not searches:
            return {
                "type": "tool",
                "name": "search_docs",
                "arguments": {"query": "alpha handbook phrase"},
            }
        if len(searches) == 1:
            return {
                "type": "tool",
                "name": "search_docs",
                "arguments": {"query": "beta handbook phrase"},
            }
        match = re.search(r"\[(\d+)\]", str(searches[-1].get("content") or ""))
        marker = match.group(1) if match else "1"
        return {"type": "answer", "content": f"Beta phrase is recorded [{marker}]"}

    monkeypatch.setattr("app.services.llm.service.mock_tool_decision", decide)

    headers = _auth_headers(f"p5-research-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Research Space")
    _upload(headers, workspace_id, "handbook-a.txt", "Alpha handbook phrase: doors close at 6.")
    _upload(headers, workspace_id, "handbook-b.txt", "Beta handbook phrase: badges expire yearly.")
    conversation_id = _conversation(headers, workspace_id)
    body = _ask(headers, workspace_id, conversation_id, "Compare the two handbook rules.")
    markers = [int(value) for value in re.findall(r"\[(\d+)\]", body["message"]["content"])]
    assert markers
    cited = body["citations"][markers[0] - 1]
    assert cited["filename"] == "handbook-b.txt"


def test_mcp_search_docs_respects_workspace_isolation() -> None:
    owner = _auth_headers(f"p5-mcp-owner-{uuid4().hex[:8]}@example.com")
    stranger = _auth_headers(f"p5-mcp-stranger-{uuid4().hex[:8]}@example.com")
    workspace_a = _workspace(owner, "MCP A")
    workspace_b = _workspace(stranger, "MCP B")
    _upload(owner, workspace_a, "secret-a.txt", "Workspace A secret: launch code ALPHA-991.")
    _upload(stranger, workspace_b, "policy-b.txt", "Visitors must sign in at reception.")

    allowed = client.post(
        "/mcp",
        headers=stranger,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "search_docs",
                "arguments": {
                    "workspace_id": workspace_b,
                    "query": "Where must visitors sign in?",
                },
            },
        },
    )
    assert allowed.status_code == 200, allowed.text
    payload = allowed.json()["result"]
    filenames = [item["filename"] for item in payload.get("citations", [])]
    assert "secret-a.txt" not in filenames

    denied = client.post(
        "/mcp",
        headers=stranger,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "search_docs",
                "arguments": {
                    "workspace_id": workspace_a,
                    "query": "What is the launch code?",
                },
            },
        },
    )
    assert denied.status_code in {200, 403}
    if denied.status_code == 200:
        assert denied.json().get("error")
    else:
        assert denied.status_code == 403
