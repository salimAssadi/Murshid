"""Phase 2 document ingestion tests."""

import os
import tempfile
from pathlib import Path
from uuid import uuid4

_upload_dir = tempfile.mkdtemp(prefix="murshid-uploads-")
os.environ["UPLOAD_DIR"] = _upload_dir

from app.core.config import get_settings

get_settings.cache_clear()

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_headers(email: str) -> dict[str, str]:
    password = "Password123"
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Doc User"},
    )
    assert reg.status_code == 201, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def test_upload_list_and_isolation() -> None:
    owner_headers = _auth_headers(f"owner-{uuid4().hex[:8]}@example.com")
    stranger_headers = _auth_headers(f"stranger-{uuid4().hex[:8]}@example.com")

    ws = client.post(
        "/workspaces",
        headers=owner_headers,
        json={"name": "Docs Space"},
    )
    assert ws.status_code == 201, ws.text
    workspace_id = ws.json()["id"]

    content = "Murshid policy.\n\nEmployees must verify identity before sharing data."
    files = {"file": ("policy.txt", content.encode("utf-8"), "text/plain")}
    uploaded = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=owner_headers,
        files=files,
    )
    assert uploaded.status_code == 201, uploaded.text
    body = uploaded.json()
    assert body["status"] == "ready"
    assert body["chunk_count"] >= 1
    document_id = body["id"]

    listed = client.get(
        f"/workspaces/{workspace_id}/documents",
        headers=owner_headers,
    )
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1

    denied = client.get(
        f"/workspaces/{workspace_id}/documents",
        headers=stranger_headers,
    )
    assert denied.status_code == 403

    detail = client.get(
        f"/workspaces/{workspace_id}/documents/{document_id}",
        headers=owner_headers,
    )
    assert detail.status_code == 200
    assert detail.json()["filename"] == "policy.txt"
    assert any(Path(_upload_dir).rglob("*policy.txt"))


def test_reject_unsupported_extension() -> None:
    headers = _auth_headers(f"badfile-{uuid4().hex[:8]}@example.com")
    ws = client.post("/workspaces", headers=headers, json={"name": "Bad Ext"})
    workspace_id = ws.json()["id"]

    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=headers,
        files={"file": ("virus.exe", b"not-a-document", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]
