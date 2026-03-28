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
               (event_id, source_id, district, locality, street_normalized, status)
               VALUES ('e1', 'ceb', 'Moka', 'Dagotiere', 'Providence Melrose', 'active')"""
        )
    yield


client = TestClient(app)


def test_create_and_list_address():
    resp = client.post("/addresses", json={
        "label": "Home",
        "full_address_raw": "Dagotiere, Moka",
        "district": "Moka",
        "locality": "Dagotiere",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["address_id"] != ""
    assert data["label"] == "Home"

    resp = client.get("/addresses")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_delete_address():
    resp = client.post("/addresses", json={
        "label": "Delete Me",
        "full_address_raw": "Test",
    })
    addr_id = resp.json()["address_id"]

    resp = client.delete(f"/addresses/{addr_id}")
    assert resp.status_code == 200


def test_match_address():
    resp = client.post("/addresses/match", json={
        "full_address_raw": "Dagotiere, Moka",
        "district": "Moka",
        "locality": "Dagotiere",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "matches" in data
    assert "outages" in data
