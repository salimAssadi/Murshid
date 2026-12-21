"""Phase 6: turn usage, estimated cost, and later budget behavior."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.services.llm.registry import LlmRuntimeConfig
from app.services.llm.service import LLMClient
from app.services.usage import estimate_cost_usd

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    registered = client.post(
        "/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Usage User"},
    )
    assert registered.status_code == 201, registered.text
    return {"Authorization": f"Bearer {registered.json()['access_token']}"}


def _workspace(headers: dict[str, str], name: str) -> int:
    created = client.post("/workspaces", headers=headers, json={"name": name})
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_mock_turn_sums_chat_usage_and_prices_it() -> None:
    headers = _auth_headers(f"usage-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Usage Space")
    uploaded = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=headers,
        files={
            "file": (
                "vacation.txt",
                b"Employees receive 21 paid vacation days each year.",
                "text/plain",
            )
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    conversation = client.post(
        f"/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": "Usage"},
    )
    assert conversation.status_code == 201, conversation.text
    conversation_id = conversation.json()["id"]
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "How many paid vacation days do employees receive?"},
    )
    assert asked.status_code == 201, asked.text
    message = asked.json()["message"]
    assert message["total_tokens"] > 18
    expected = estimate_cost_usd(
        model="mock-llm",
        prompt_tokens=message["prompt_tokens"],
        completion_tokens=message["completion_tokens"],
    )
    assert expected is not None
    assert message["estimated_cost_usd"] == expected

    listed = client.get(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assistant = [row for row in listed.json() if row["role"] == "assistant"][-1]
    assert assistant["total_tokens"] == message["total_tokens"]
    assert assistant["estimated_cost_usd"] == expected


def test_embedding_call_does_not_change_usage_snapshot() -> None:
    llm = LLMClient(
        LlmRuntimeConfig(
            llm_model="openai/gpt-4o-mini",
            embedding_model="openai/text-embedding-3-small",
            embedding_dimensions=1536,
            rag_top_k=5,
            mock_mode=True,
            source="test",
            api_base=None,
            api_key=None,
        )
    )
    before = llm.usage_snapshot()
    llm.embed_texts(["vacation policy"])
    assert llm.usage_snapshot() == before
    llm.complete(messages=[{"role": "user", "content": "hello"}])
    after = llm.usage_snapshot()
    assert after["prompt_tokens"] == 11
    assert after["completion_tokens"] == 7
    assert after["total_tokens"] == 18


def _conversation(headers: dict[str, str], workspace_id: int) -> int:
    created = client.post(
        f"/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": "Budget"},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_zero_budget_rejects_before_saving_the_question() -> None:
    headers = _auth_headers(f"budget-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Budget Space")
    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={"daily_budget_usd": 0},
    )
    assert patched.status_code == 200, patched.text
    conversation_id = _conversation(headers, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "How many paid vacation days do employees receive?"},
    )
    assert asked.status_code == 429, asked.text
    listed = client.get(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assert listed.json() == []


def test_arabic_budget_error_and_member_cannot_change_budget() -> None:
    owner_email = f"owner-{uuid4().hex[:10]}@example.com"
    member_email = f"member-{uuid4().hex[:10]}@example.com"
    owner = _auth_headers(owner_email)
    member = _auth_headers(member_email)
    workspace_id = _workspace(owner, "Member Budget Space")
    added = client.post(
        f"/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": member_email, "role": "member"},
    )
    assert added.status_code == 201, added.text
    denied = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=member,
        json={"daily_budget_usd": 1},
    )
    assert denied.status_code == 403, denied.text
    allowed = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=owner,
        json={"daily_budget_usd": 0},
    )
    assert allowed.status_code == 200, allowed.text
    conversation_id = _conversation(owner, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=owner,
        json={"question": "كم يوم إجازة مدفوعة؟"},
    )
    assert asked.status_code == 429, asked.text
    assert "ميزانية" in asked.json()["detail"]


def test_outsider_cannot_read_usage() -> None:
    owner = _auth_headers(f"usage-owner-{uuid4().hex[:10]}@example.com")
    outsider = _auth_headers(f"usage-out-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(owner, "Private Usage")
    response = client.get(f"/workspaces/{workspace_id}/usage", headers=outsider)
    assert response.status_code in {403, 404}


def test_unset_budget_does_not_block_a_question() -> None:
    headers = _auth_headers(f"nobudget-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Open Space")
    conversation_id = _conversation(headers, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "hi"},
    )
    assert asked.status_code == 201, asked.text
    usage = client.get(f"/workspaces/{workspace_id}/usage", headers=headers)
    assert usage.status_code == 200, usage.text
    body = usage.json()
    assert body["daily_budget_usd"] is None
    assert body["total_tokens"] > 0


def test_budget_without_model_price_rejects_before_save(monkeypatch) -> None:
    headers = _auth_headers(f"noprice-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "No Price Space")
    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={"daily_budget_usd": 5},
    )
    assert patched.status_code == 200, patched.text
    monkeypatch.setattr("app.services.usage.estimate_cost_usd", lambda **_kwargs: None)
    conversation_id = _conversation(headers, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "hello"},
    )
    assert asked.status_code == 429, asked.text
    listed = client.get(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
    )
    assert listed.json() == []


def test_reject_approval_still_works_after_budget_exhaustion() -> None:
    headers = _auth_headers(f"hitl-budget-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Approval Budget")
    conversation_id = _conversation(headers, workspace_id)
    pending = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "Create an internal ticket for laptop replacement"},
    )
    assert pending.status_code == 201, pending.text
    approval_id = pending.json()["pending_approval"]["id"]

    approve_conversation = _conversation(headers, workspace_id)
    approve_pending = client.post(
        f"/workspaces/{workspace_id}/conversations/{approve_conversation}/messages",
        headers=headers,
        json={"question": "Create an internal ticket for laptop replacement"},
    )
    assert approve_pending.status_code == 201, approve_pending.text
    approve_id = approve_pending.json()["pending_approval"]["id"]

    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={"daily_budget_usd": 0},
    )
    assert patched.status_code == 200, patched.text
    rejected = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval_id}/reject",
        headers=headers,
    )
    assert rejected.status_code == 200, rejected.text

    second_conversation = _conversation(headers, workspace_id)
    # Budget is already 0, so this question cannot create a new approval.
    blocked = client.post(
        f"/workspaces/{workspace_id}/conversations/{second_conversation}/messages",
        headers=headers,
        json={"question": "Create an internal ticket for laptop replacement"},
    )
    assert blocked.status_code == 429, blocked.text
    approved = client.post(
        f"/workspaces/{workspace_id}/approvals/{approve_id}/approve",
        headers=headers,
    )
    assert approved.status_code == 429, approved.text


def test_english_budget_error_and_member_can_read_usage() -> None:
    owner_email = f"usage-en-{uuid4().hex[:10]}@example.com"
    member_email = f"usage-member-{uuid4().hex[:10]}@example.com"
    owner = _auth_headers(owner_email)
    member = _auth_headers(member_email)
    workspace_id = _workspace(owner, "English Budget Space")
    added = client.post(
        f"/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": member_email, "role": "member"},
    )
    assert added.status_code == 201, added.text
    readable = client.get(f"/workspaces/{workspace_id}/usage", headers=member)
    assert readable.status_code == 200, readable.text
    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=owner,
        json={"daily_budget_usd": 0},
    )
    assert patched.status_code == 200, patched.text
    conversation_id = _conversation(owner, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=owner,
        json={"question": "How many paid vacation days do employees receive?"},
    )
    assert asked.status_code == 429, asked.text
    assert "daily usage budget" in asked.json()["detail"]


def test_omitted_budget_field_does_not_clear_the_limit() -> None:
    headers = _auth_headers(f"budget-omit-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Budget Omit Space")
    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={"daily_budget_usd": 1.5},
    )
    assert patched.status_code == 200, patched.text
    omitted = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={},
    )
    assert omitted.status_code == 422, omitted.text
    usage = client.get(f"/workspaces/{workspace_id}/usage", headers=headers)
    assert usage.status_code == 200, usage.text
    assert usage.json()["daily_budget_usd"] == 1.5


def test_live_provider_label_prices_with_the_workspace_model_key(monkeypatch) -> None:
    from app.core.config import get_settings
    from app.services.llm.config import LlmConfigService

    headers = _auth_headers(f"live-price-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Live Price Space")
    settings = get_settings()
    monkeypatch.setattr(
        settings,
        "llm_price_table",
        {"openai/gpt-4o-mini": {"input_per_1k": 1.0, "output_per_1k": 2.0}},
    )

    original_resolve = LlmConfigService.resolve_for_workspace

    def resolve_live(self, workspace_id: int):
        runtime = original_resolve(self, workspace_id)
        return LlmRuntimeConfig(
            llm_model="openai/gpt-4o-mini",
            embedding_model=runtime.embedding_model,
            embedding_dimensions=runtime.embedding_dimensions,
            rag_top_k=runtime.rag_top_k,
            mock_mode=False,
            source=runtime.source,
            api_base=runtime.api_base,
            api_key="test-key",
        )

    def fake_tools(self, **_kwargs):
        payload = {
            "type": "answer",
            "content": "Hello from the workspace assistant.",
            "model": "gpt-4o-mini",
            "latency_ms": 1,
            "prompt_tokens": 11,
            "completion_tokens": 7,
            "total_tokens": 18,
        }
        self._record_chat_usage(payload)
        return payload

    monkeypatch.setattr(LlmConfigService, "resolve_for_workspace", resolve_live)
    monkeypatch.setattr(LLMClient, "complete_with_tools", fake_tools)
    monkeypatch.setattr(
        LLMClient,
        "complete",
        lambda self, **_kwargs: fake_tools(self),
    )

    conversation_id = _conversation(headers, workspace_id)
    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "Hello"},
    )
    assert asked.status_code == 201, asked.text
    assert asked.json()["message"]["estimated_cost_usd"] == 0.025
    usage = client.get(f"/workspaces/{workspace_id}/usage", headers=headers)
    assert usage.status_code == 200, usage.text
    assert usage.json()["estimated_cost_usd"] == 0.025
    assert usage.json()["price_configured"] is True


def test_arabic_approval_budget_error_uses_the_original_question() -> None:
    headers = _auth_headers(f"hitl-ar-{uuid4().hex[:10]}@example.com")
    workspace_id = _workspace(headers, "Arabic Approval Budget")
    conversation_id = _conversation(headers, workspace_id)
    pending = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "Create an internal ticket لاستبدال الحاسوب"},
    )
    assert pending.status_code == 201, pending.text
    approval = pending.json().get("pending_approval")
    assert approval, pending.text
    patched = client.patch(
        f"/workspaces/{workspace_id}/usage/budget",
        headers=headers,
        json={"daily_budget_usd": 0},
    )
    assert patched.status_code == 200, patched.text
    approved = client.post(
        f"/workspaces/{workspace_id}/approvals/{approval['id']}/approve",
        headers=headers,
    )
    assert approved.status_code == 429, approved.text
    assert "ميزانية" in approved.json()["detail"]


def test_budget_check_locks_the_workspace_settings_row() -> None:
    from sqlalchemy import event

    from app.core.database import engine

    statements: list[str] = []

    def capture(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        headers = _auth_headers(f"budget-lock-{uuid4().hex[:10]}@example.com")
        workspace_id = _workspace(headers, "Budget Lock Space")
        patched = client.patch(
            f"/workspaces/{workspace_id}/usage/budget",
            headers=headers,
            json={"daily_budget_usd": 5},
        )
        assert patched.status_code == 200, patched.text
        conversation_id = _conversation(headers, workspace_id)
        asked = client.post(
            f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
            headers=headers,
            json={"question": "hi"},
        )
        assert asked.status_code == 201, asked.text
    finally:
        event.remove(engine, "before_cursor_execute", capture)

    locked = [sql for sql in statements if "FOR UPDATE" in sql.upper()]
    assert locked, "budget enforcement must lock the workspace settings row"
