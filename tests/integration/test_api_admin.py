from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.db import init_db


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    init_db(db_path)
    yield


client = TestClient(app)


def test_list_runs():
    resp = client.get("/runs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_parser_failures():
    resp = client.get("/parser/failures")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
