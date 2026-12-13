"""Authentication and identity endpoints under /api/v1."""

from __future__ import annotations

import httpx

EMAIL = "ada@example.com"
PASSWORD = "supersecret123"


async def _register(
    api: httpx.AsyncClient,
    *,
    email: str = EMAIL,
    password: str = PASSWORD,
    full_name: str | None = "Ada Lovelace",
) -> httpx.Response:
    return await api.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )


async def test_register_login_and_me(api: httpx.AsyncClient) -> None:
    created = await _register(api)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == EMAIL
    assert body["user"]["id"]

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me = await api.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200, me.text
    assert me.json()["email"] == EMAIL

    login = await api.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert login.status_code == 200, login.text
    assert login.json()["access_token"]


async def test_duplicate_email_conflicts(api: httpx.AsyncClient) -> None:
    assert (await _register(api)).status_code == 201
    duplicate = await _register(api, full_name=None)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "conflict"


async def test_wrong_password_is_rejected(api: httpx.AsyncClient) -> None:
    assert (await _register(api)).status_code == 201
    response = await api.post("/api/v1/auth/login", json={"email": EMAIL, "password": "not-the-password"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"


async def test_unknown_email_is_rejected(api: httpx.AsyncClient) -> None:
    response = await api.post("/api/v1/auth/login", json={"email": "missing@example.com", "password": PASSWORD})
    assert response.status_code == 401


async def test_short_password_fails_validation(api: httpx.AsyncClient) -> None:
    response = await _register(api, password="short")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_missing_and_invalid_tokens_are_rejected(api: httpx.AsyncClient) -> None:
    missing = await api.get("/api/v1/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "authentication_failed"

    invalid = await api.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert invalid.status_code == 401

    wrong_scheme = await api.get("/api/v1/auth/me", headers={"Authorization": "Basic abc"})
    assert wrong_scheme.status_code == 401
