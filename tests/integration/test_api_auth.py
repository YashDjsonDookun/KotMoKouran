from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient):
    r = client.post(
        "/auth/register",
        json={"email": "New.User@test.mu", "password": "mysecure12"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["user_id"]
    assert body["email"] == "new.user@test.mu"
    assert body["access_token"]

    r2 = client.post(
        "/auth/login",
        json={"email": "new.user@test.mu", "password": "wrong"},
    )
    assert r2.status_code == 401

    r3 = client.post(
        "/auth/login",
        json={"email": "new.user@test.mu", "password": "mysecure12"},
    )
    assert r3.status_code == 200
    assert r3.json()["access_token"]


def test_register_duplicate_email(client: TestClient):
    body = {"email": "dup@test.mu", "password": "goodpass12"}
    assert client.post("/auth/register", json=body).status_code == 200
    assert client.post("/auth/register", json=body).status_code == 409


def test_register_weak_password(client: TestClient):
    r = client.post(
        "/auth/register",
        json={"email": "weak@test.mu", "password": "12345678901"},
    )
    assert r.status_code == 422
