from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.config import reset_settings
from app.core.db import init_db


@pytest.fixture
def api_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("KOTMOKOURAN_JWT_SECRET", "test-secret-key-for-jwt-signing-32!!")
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_API_KEY", raising=False)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_REQUIRE_API_KEY", raising=False)
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_PASSWORD", raising=False)
    reset_settings()
    db_path = tmp_path / "integration.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    init_db(db_path)
    return db_path


@pytest.fixture
def client(api_env: Path) -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/auth/register",
        json={"email": "user@test.mu", "password": "goodpass12"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
