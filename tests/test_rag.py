"""Phase 3 basic RAG tests (mock mode, LangGraph retrieve/generate)."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Rag User"},
    )
    assert reg.status_code == 201, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def test_rag_ask_with_citations_and_isolation() -> None:
    owner = _auth_headers(f"rag-owner-{uuid4().hex[:8]}@example.com")
    stranger = _auth_headers(f"rag-stranger-{uuid4().hex[:8]}@example.com")

    ws = client.post("/workspaces", headers=owner, json={"name": "RAG Space"})
    assert ws.status_code == 201, ws.text
    workspace_id = ws.json()["id"]

    content = (
        "Murshid vacation policy.\n\n"
        "Employees receive 21 paid vacation days each year.\n\n"
        "Requests must be approved by a manager."
    )
    uploaded = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=owner,
        files={"file": ("vacation.txt", content.encode("utf-8"), "text/plain")},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["status"] == "ready"

    conversation = client.post(
        f"/workspaces/{workspace_id}/conversations",
        headers=owner,
        json={"title": "Policy questions"},
    )
    assert conversation.status_code == 201, conversation.text
    conversation_id = conversation.json()["id"]

    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=owner,
        json={"question": "How many vacation days do employees get?"},
    )
    assert asked.status_code == 201, asked.text
    body = asked.json()
    assert body["message"]["role"] == "assistant"
    assert body["message"]["content"]
    assert body["route"] == "agent"
    assert isinstance(body["citations"], list)
    assert len(body["citations"]) >= 1
    assert "search_docs" in [item["name"] for item in body["tool_trace"]]

    denied = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=stranger,
        json={"question": "Should fail"},
    )
    assert denied.status_code == 403

    follow_up = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=owner,
        json={"question": "Who must approve vacation requests?"},
    )
    assert follow_up.status_code == 201, follow_up.text
    history = client.get(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=owner,
    )
    assert history.status_code == 200, history.text
    roles = [item["role"] for item in history.json()]
    assert roles == ["user", "assistant", "user", "assistant"]
