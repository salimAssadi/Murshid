"""Knowledge Plane: hybrid fusion, refusal, isolation, and retrieval traces."""

import re
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.langgraph.rag.fusion import reciprocal_rank_fusion
from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Knowledge User"},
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


def _conversation(headers: dict[str, str], workspace_id: int) -> int:
    created = client.post(
        f"/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": "Knowledge"},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_rrf_prefers_chunks_ranked_high_by_both_retrievers() -> None:
    fused = reciprocal_rank_fusion(
        dense_ids=[10, 20, 30],
        sparse_ids=[20, 40, 10],
        k=60,
    )
    assert fused[0] == 20
    assert set(fused[:3]) == {10, 20, 40}


def test_in_knowledge_question_cites_policy_and_returns_trace() -> None:
    headers = _auth_headers(f"kp-hit-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Knowledge Hit")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy.\n\nEmployees receive 21 paid vacation days each year.\n\n"
        "Requests must be approved by a manager.",
    )
    conversation_id = _conversation(headers, workspace_id)

    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "How many vacation days do employees get?"},
    )
    assert asked.status_code == 201, asked.text
    body = asked.json()
    assert body["route"] == "agent"
    assert body["refused"] is False
    assert body["citations"]
    assert body["citations"][0]["filename"] == "vacation.txt"
    assert "search_docs" in [item["name"] for item in body["tool_trace"]]
    assert body["citations"][0]["score"] is not None
    assert body["citations"][0]["sparse_score"] is not None
    assert "21" in body["message"]["content"] or "vacation" in body["message"]["content"].lower()
    assert "[1]" in body["message"]["content"]
    markers = [int(value) for value in re.findall(r"\[(\d+)\]", body["message"]["content"])]
    assert all(1 <= marker <= len(body["citations"]) for marker in markers)
    retrieval = body["retrieval"]
    assert any(candidate["sparse_score"] is not None for candidate in retrieval["candidates"])
    assert retrieval["decision"] == "generate"
    assert retrieval["original_query"]
    assert retrieval["rewritten_query"]
    assert retrieval["candidates"]
    assert retrieval["candidates"][0]["chunk_id"] == body["citations"][0]["chunk_id"]

    traced = client.get(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages/"
        f"{body['message']['id']}/retrieval",
        headers=headers,
    )
    assert traced.status_code == 200, traced.text
    assert traced.json()["decision"] == "generate"


def test_out_of_knowledge_question_is_refused() -> None:
    headers = _auth_headers(f"kp-miss-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Knowledge Miss")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy. Employees receive 21 paid vacation days each year.",
    )
    conversation_id = _conversation(headers, workspace_id)

    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "What is the CEO's personal phone number?"},
    )
    assert asked.status_code == 201, asked.text
    body = asked.json()
    assert body["refused"] is True
    assert body["citations"] == []
    assert body["retrieval"]["decision"] == "refuse"
    assert "enough information" in body["message"]["content"].lower()


def test_standalone_out_of_knowledge_follow_up_is_refused() -> None:
    headers = _auth_headers(f"kp-follow-miss-{uuid4().hex[:8]}@example.com")
    workspace_id = _workspace(headers, "Knowledge Follow Miss")
    _upload(
        headers,
        workspace_id,
        "vacation.txt",
        "Murshid vacation policy.\n\nEmployees receive 21 paid vacation days each year.\n\n"
        "Requests must be approved by a manager.",
    )
    conversation_id = _conversation(headers, workspace_id)

    first = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "How many vacation days do employees get?"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["refused"] is False

    asked = client.post(
        f"/workspaces/{workspace_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "What is the CEO personal phone number?"},
    )
    assert asked.status_code == 201, asked.text
    body = asked.json()
    assert body["refused"] is True
    assert body["citations"] == []
    assert body["retrieval"]["decision"] == "refuse"
    assert body["retrieval"]["rewritten_query"] == "What is the CEO personal phone number?"


def test_sparse_and_dense_retrieval_stay_inside_workspace() -> None:
    owner = _auth_headers(f"kp-owner-{uuid4().hex[:8]}@example.com")
    other = _auth_headers(f"kp-other-{uuid4().hex[:8]}@example.com")
    workspace_a = _workspace(owner, "Space A")
    workspace_b = _workspace(other, "Space B")
    _upload(
        owner,
        workspace_a,
        "secret-a.txt",
        "Workspace A secret: the launch code is ALPHA-991.",
    )
    _upload(
        other,
        workspace_b,
        "policy-b.txt",
        "Workspace B policy: visitors must sign in at reception.",
    )
    conversation_b = _conversation(other, workspace_b)

    asked = client.post(
        f"/workspaces/{workspace_b}/conversations/{conversation_b}/messages",
        headers=other,
        json={"question": "What is the launch code ALPHA-991?"},
    )
    assert asked.status_code == 201, asked.text
    body = asked.json()
    filenames = [item["filename"] for item in body["citations"]]
    assert "secret-a.txt" not in filenames
    assert body["refused"] is True
