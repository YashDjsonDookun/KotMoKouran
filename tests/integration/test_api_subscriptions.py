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
            """INSERT INTO saved_addresses
               (address_id, user_id, label, full_address_raw, active, created_at)
               VALUES ('addr1', 'default', 'Home', 'Dagotiere Moka', 1, '2026-01-01')"""
        )
    yield


client = TestClient(app)


def test_create_subscription():
    resp = client.post("/subscriptions", json={
        "address_id": "addr1",
        "channel": "email",
        "recipient": "test@example.com",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["subscription_id"] != ""
    assert data["channel"] == "email"


def test_list_subscriptions():
    client.post("/subscriptions", json={
        "address_id": "addr1",
        "channel": "telegram",
        "recipient": "123456",
    })
    resp = client.get("/subscriptions")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_create_subscription_invalid_address():
    resp = client.post("/subscriptions", json={
        "address_id": "nonexistent",
        "channel": "email",
        "recipient": "test@example.com",
    })
    assert resp.status_code == 404


def test_patch_subscription_toggle():
    r = client.post("/subscriptions", json={
        "address_id": "addr1",
        "channel": "telegram",
        "recipient": "patchtoggle",
    })
    sid = r.json()["subscription_id"]
    r_off = client.patch(f"/subscriptions/{sid}", json={"enabled": False})
    assert r_off.status_code == 200
    assert r_off.json()["enabled"] in (0, False)
    r_on = client.patch(f"/subscriptions/{sid}", json={"enabled": True})
    assert r_on.status_code == 200
    assert r_on.json()["enabled"] in (1, True)


def test_patch_subscription_not_found():
    resp = client.patch("/subscriptions/nope", json={"enabled": True})
    assert resp.status_code == 404


def test_delete_subscription_not_found():
    resp = client.delete("/subscriptions/nope")
    assert resp.status_code == 404
