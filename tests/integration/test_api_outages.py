from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.db import init_db, get_connection


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    init_db(db_path)

    with get_connection(db_path) as conn:
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized,
                status, start_time, end_time_expected)
               VALUES ('e1', 'ceb', 'Moka', 'Dagotiere', 'Providence',
                'active', '2026-03-28T14:00:00', '2026-03-28T16:00:00')"""
        )
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized,
                status, start_time, end_time_expected)
               VALUES ('e2', 'ceb', 'Flacq', 'Centre de Flacq', 'Royal Road',
                'upcoming', '2026-03-29T08:00:00', '2026-03-29T12:00:00')"""
        )
    yield


client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_active_outages():
    resp = client.get("/outages/active")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["district"] == "Moka"


def test_upcoming_outages():
    resp = client.get("/outages/upcoming")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["district"] == "Flacq"


def test_search_by_district():
    resp = client.get("/outages/search?district=Moka")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1


def test_search_no_results():
    resp = client.get("/outages/search?district=Savanne")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_outage_by_id():
    resp = client.get("/outages/e1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["event"]["event_id"] == "e1"


def test_get_outage_not_found():
    resp = client.get("/outages/nonexistent")
    assert resp.status_code == 404


def test_cleared_recent():
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized,
                status, cleared_at, display_time)
               VALUES ('e_cleared_old', 'ceb', 'Moka', 'Old', 'Street',
                'cleared', '2020-01-01T12:00:00+00:00', 'old')"""
        )
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized,
                status, cleared_at, display_time)
               VALUES ('e_cleared_new', 'ceb', 'Flacq', 'New', 'Road',
                'cleared', '2099-06-01T12:00:00+00:00', 'new')"""
        )
    resp = client.get("/outages/cleared/recent?hours=48")
    assert resp.status_code == 200
    data = resp.json()
    ids = {r["event_id"] for r in data}
    assert "e_cleared_new" in ids
    assert "e_cleared_old" not in ids
