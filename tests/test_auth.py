"""Tests for authentication and profile."""

from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient) -> None:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "a@b.com", "password": "longenough"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "a@b.com"

    r2 = client.post(
        "/api/v1/auth/login",
        json={"email": "a@b.com", "password": "longenough"},
    )
    assert r2.status_code == 200
    assert "access_token" in r2.json()


def test_register_duplicate(client: TestClient) -> None:
    body = {"email": "dup@b.com", "password": "longenough"}
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    dup = client.post("/api/v1/auth/register", json=body)
    assert dup.status_code == 409


def test_login_invalid(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "c@b.com", "password": "longenough"},
    )
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "c@b.com", "password": "wrong-pass"},
    )
    assert bad.status_code == 401


def test_me_requires_auth(client: TestClient) -> None:
    assert client.get("/api/v1/users/me").status_code == 401


def test_me_ok(client: TestClient, auth_headers: dict[str, str]) -> None:
    me = client.get("/api/v1/users/me", headers=auth_headers)
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"
