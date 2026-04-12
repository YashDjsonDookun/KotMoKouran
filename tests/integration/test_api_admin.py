from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.config import reset_settings
from app.core.db import init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_API_KEY", raising=False)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_REQUIRE_API_KEY", raising=False)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_PASSWORD", raising=False)
    init_db(db_path)
    reset_settings()
    return TestClient(app)


def test_list_runs(client: TestClient):
    resp = client.get("/runs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_parser_failures(client: TestClient):
    resp = client.get("/parser/failures")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_runs_requires_api_key_when_configured(client: TestClient, monkeypatch):
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_API_KEY", "integration-admin-key-9")
    reset_settings()
    assert client.get("/runs").status_code == 401
    assert (
        client.get("/runs", headers={"X-Admin-Api-Key": "integration-admin-key-9"}).status_code
        == 200
    )
    tok = client.post(
        "/auth/admin/token", json={"secret": "integration-admin-key-9"}
    ).json()["access_token"]
    assert (
        client.get("/runs", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
    )


def test_runs_rejects_wrong_api_key(client: TestClient, monkeypatch):
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_API_KEY", "correct-key")
    reset_settings()
    r = client.get("/runs", headers={"X-Admin-Api-Key": "wrong-key"})
    assert r.status_code == 401


def test_require_api_key_without_key_configured(client: TestClient, monkeypatch):
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_API_KEY", raising=False)
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_REQUIRE_API_KEY", "1")
    reset_settings()
    assert client.get("/runs").status_code == 503


def test_admin_token_password_only(client: TestClient, monkeypatch):
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_PASSWORD", "ui-gate-secret-99")
    reset_settings()
    assert client.post("/auth/admin/token", json={"secret": "wrong"}).status_code == 401
    r = client.post("/auth/admin/token", json={"secret": "ui-gate-secret-99"})
    assert r.status_code == 200
    tok = r.json()["access_token"]
    assert client.get("/runs", headers={"Authorization": f"Bearer {tok}"}).status_code == 200


def test_admin_token_disabled_when_no_credential(client: TestClient, monkeypatch):
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_API_KEY", raising=False)
    reset_settings()
    assert client.post("/auth/admin/token", json={"secret": "x"}).status_code == 503


def test_admin_jwt_forbidden_on_user_routes(client: TestClient, monkeypatch):
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_API_KEY", "adm-key-only")
    reset_settings()
    tok = client.post("/auth/admin/token", json={"secret": "adm-key-only"}).json()["access_token"]
    r = client.get("/addresses", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403


def test_user_jwt_rejected_on_secured_admin_routes(client: TestClient, monkeypatch, auth_headers):
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_API_KEY", "only-admins")
    reset_settings()
    assert client.get("/runs", headers=auth_headers).status_code == 401
