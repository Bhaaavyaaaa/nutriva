"""End-to-end auth flow tests through the API, including user isolation."""

from __future__ import annotations

from tests.conftest import register


def test_register_returns_token_and_public_user(client):
    resp = register(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "asha@example.com"
    assert body["user"]["onboarding_complete"] is False
    assert "hashed_password" not in body["user"]  # never leaked


def test_duplicate_email_is_rejected(client):
    register(client)
    resp = register(client)  # same email again
    assert resp.status_code == 409


def test_login_success_and_failure(client):
    register(client)
    ok = client.post(
        "/api/auth/login",
        json={"email": "asha@example.com", "password": "strongpass1"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post(
        "/api/auth/login",
        json={"email": "asha@example.com", "password": "wrongpass"},
    )
    assert bad.status_code == 401
    # Generic message — does not reveal whether the email exists.
    assert bad.json()["detail"] == "Invalid email or password."


def test_me_requires_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": "Bearer garbage"}
        ).status_code
        == 401
    )


def test_me_returns_the_authenticated_user(client):
    token = register(client).json()["access_token"]
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "asha@example.com"


def test_users_are_isolated(client):
    """A token minted for user A must resolve to A, never B — the foundation of
    per-user data isolation that Phase 2's tables depend on."""
    tok_a = register(client, name="Asha", email="a@example.com").json()["access_token"]
    tok_b = register(client, name="Bilal", email="b@example.com").json()["access_token"]

    a = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_a}"}).json()
    b = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_b}"}).json()

    assert a["email"] == "a@example.com"
    assert b["email"] == "b@example.com"
    assert a["id"] != b["id"]
