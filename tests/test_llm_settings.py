"""Workspace LLM settings + provider/model catalogs."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": "Password123", "full_name": "LLM User"},
    )
    assert reg.status_code == 201, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def test_provider_catalog_models_and_workspace_override() -> None:
    owner = _auth_headers(f"llm-owner-{uuid4().hex[:8]}@example.com")
    member_email = f"llm-member-{uuid4().hex[:8]}@example.com"
    member = _auth_headers(member_email)

    catalog = client.get("/llm/providers", headers=owner)
    assert catalog.status_code == 200, catalog.text
    by_id = {item["id"]: item for item in catalog.json()}
    assert "openai" in by_id
    assert "openai_compatible" in by_id
    assert "litellm_proxy" in by_id
    assert by_id["openai_compatible"]["requires_api_base"] is True
    assert by_id["litellm_proxy"]["env_key"] == "LITELLM_PROXY_API_KEY"
    assert by_id["openai"]["chat_models"]
    assert by_id["openai"]["env_key"] == "OPENAI_API_KEY"

    models = client.get("/llm/models", headers=owner)
    assert models.status_code == 200, models.text
    assert any(m["kind"] == "chat" for m in models.json())
    assert any(m["kind"] == "embedding" for m in models.json())

    chat_only = client.get("/llm/models?kind=chat", headers=owner)
    assert all(m["kind"] == "chat" for m in chat_only.json())

    ws = client.post("/workspaces", headers=owner, json={"name": "LLM Prefs"})
    assert ws.status_code == 201, ws.text
    workspace_id = ws.json()["id"]

    defaults = client.get(f"/workspaces/{workspace_id}/llm-settings", headers=owner)
    assert defaults.status_code == 200, defaults.text
    body = defaults.json()
    assert body["source"] == "defaults"
    assert "/" in body["llm_model"]
    assert "api_key" not in body

    updated = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=owner,
        json={
            "llm_model": "anthropic/claude-sonnet-4-5",
            "rag_top_k": 3,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["source"] == "workspace"
    assert updated.json()["llm_model"] == "anthropic/claude-sonnet-4-5"
    assert updated.json()["rag_top_k"] == 3
    assert updated.json()["chat_provider"] == "anthropic"

    add = client.post(
        f"/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": member_email, "role": "member"},
    )
    assert add.status_code in (200, 201), add.text

    denied = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=member,
        json={"rag_top_k": 7},
    )
    assert denied.status_code == 403

    readable = client.get(f"/workspaces/{workspace_id}/llm-settings", headers=member)
    assert readable.status_code == 200
    assert readable.json()["rag_top_k"] == 3


def test_openai_compatible_endpoint_settings() -> None:
    owner = _auth_headers(f"llm-compat-{uuid4().hex[:8]}@example.com")
    ws = client.post("/workspaces", headers=owner, json={"name": "Compat"})
    workspace_id = ws.json()["id"]

    updated = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=owner,
        json={
            "llm_model": "openai/mistral",
            "embedding_model": "openai/text-embedding-3-small",
            "api_base": "http://127.0.0.1:8001/v1",
            "api_key": "sk-local-dummy",
        },
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["api_base"] == "http://127.0.0.1:8001/v1"
    assert body["has_api_key"] is True
    assert "api_key" not in body
    assert "sk-local" not in str(body)


def test_litellm_proxy_requires_base_and_key() -> None:
    owner = _auth_headers(f"llm-proxy-{uuid4().hex[:8]}@example.com")
    ws = client.post("/workspaces", headers=owner, json={"name": "Proxy"})
    workspace_id = ws.json()["id"]

    missing = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=owner,
        json={"llm_model": "litellm_proxy/my-model"},
    )
    assert missing.status_code == 400

    ok = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=owner,
        json={
            "llm_model": "litellm_proxy/my-model",
            "api_base": "http://127.0.0.1:4000",
            "api_key": "sk-proxy",
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["chat_provider"] == "litellm_proxy"
    assert ok.json()["has_api_key"] is True


def test_reject_unknown_provider() -> None:
    owner = _auth_headers(f"llm-bad-{uuid4().hex[:8]}@example.com")
    ws = client.post("/workspaces", headers=owner, json={"name": "Bad Provider"})
    workspace_id = ws.json()["id"]

    bad = client.patch(
        f"/workspaces/{workspace_id}/llm-settings",
        headers=owner,
        json={"llm_model": "unknownvendor/foo"},
    )
    assert bad.status_code == 400
