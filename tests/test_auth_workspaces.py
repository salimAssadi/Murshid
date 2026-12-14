"""Phase 1 integration smoke tests against the local database."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10]}@example.com"


def test_register_login_me_and_workspace_isolation() -> None:
    owner_email = _unique_email("owner")
    member_email = _unique_email("member")
    password = "Password123"

    owner_reg = client.post(
        "/auth/register",
        json={
            "email": owner_email,
            "password": password,
            "full_name": "Owner User",
        },
    )
    assert owner_reg.status_code == 201, owner_reg.text
    owner_token = owner_reg.json()["access_token"]

    member_reg = client.post(
        "/auth/register",
        json={
            "email": member_email,
            "password": password,
            "full_name": "Member User",
        },
    )
    assert member_reg.status_code == 201, member_reg.text
    member_token = member_reg.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {owner_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == owner_email

    created = client.post(
        "/workspaces",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"name": "Acme Knowledge"},
    )
    assert created.status_code == 201, created.text
    workspace_id = created.json()["id"]

    # Non-member cannot read workspace
    denied = client.get(
        f"/workspaces/{workspace_id}",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert denied.status_code == 403

    added = client.post(
        f"/workspaces/{workspace_id}/members",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"email": member_email, "role": "member"},
    )
    assert added.status_code == 201, added.text

    allowed = client.get(
        f"/workspaces/{workspace_id}",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["id"] == workspace_id

    # Member cannot add another admin (needs admin role)
    stranger_email = _unique_email("stranger")
    client.post(
        "/auth/register",
        json={
            "email": stranger_email,
            "password": password,
            "full_name": "Stranger",
        },
    )
    forbidden_add = client.post(
        f"/workspaces/{workspace_id}/members",
        headers={"Authorization": f"Bearer {member_token}"},
        json={"email": stranger_email, "role": "member"},
    )
    assert forbidden_add.status_code == 403


def test_login_rejects_bad_password() -> None:
    email = _unique_email("login")
    client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "Password123",
            "full_name": "Login User",
        },
    )
    bad = client.post(
        "/auth/login",
        json={"email": email, "password": "wrong-password"},
    )
    assert bad.status_code == 401
    assert bad.json()["detail"] == "Invalid credentials"
