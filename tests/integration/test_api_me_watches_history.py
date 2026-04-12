from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.db import get_connection


def test_get_patch_me(client: TestClient, auth_headers: dict[str, str]):
    r = client.get("/users/me", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "user@test.mu"
    assert r.json()["preferred_districts"] == []

    r2 = client.patch(
        "/users/me",
        headers=auth_headers,
        json={"preferred_districts": ["Moka", "Flacq", "Unknown"]},
    )
    assert r2.status_code == 200
    assert r2.json()["preferred_districts"] == ["Moka", "Flacq"]


def test_watches_crud(client: TestClient, auth_headers: dict[str, str], api_env):
    with get_connection(api_env) as conn:
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized, status)
               VALUES ('evt_watch', 'ceb', 'Moka', 'Dagotiere', 'x', 'active')"""
        )

    r = client.get("/watches", headers=auth_headers)
    assert r.status_code == 200
    assert r.json() == []

    r2 = client.post("/watches", headers=auth_headers, json={"event_id": "evt_watch"})
    assert r2.status_code == 200
    assert r2.json()["event_id"] == "evt_watch"

    r3 = client.post("/watches", headers=auth_headers, json={"event_id": "evt_watch"})
    assert r3.status_code == 409

    r4 = client.delete("/watches/evt_watch", headers=auth_headers)
    assert r4.status_code == 200


def test_address_history(client: TestClient, auth_headers: dict[str, str], api_env):
    with get_connection(api_env) as conn:
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized, status)
               VALUES ('evt_hist', 'ceb', 'Moka', 'Dagotiere', 'x', 'cleared')"""
        )

    addr = client.post(
        "/addresses",
        json={"label": "H", "full_address_raw": "Dagotiere"},
        headers=auth_headers,
    ).json()["address_id"]

    with get_connection(api_env) as conn:
        conn.execute(
            """INSERT INTO address_matches
               (match_id, address_id, event_id, match_confidence, match_reason,
                is_currently_relevant, computed_at)
               VALUES ('m1', ?, 'evt_hist', 1.0, 'test', 0, '2026-01-01T00:00:00+00:00')""",
            (addr,),
        )

    r = client.get(f"/addresses/{addr}/history", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["address"]["address_id"] == addr
    assert len(body["entries"]) == 1
    assert body["entries"][0]["event_id"] == "evt_hist"


def test_me_requires_auth(client: TestClient):
    assert client.get("/users/me").status_code == 401


def test_watches_require_auth(client: TestClient):
    assert client.get("/watches").status_code == 401
    assert client.post("/watches", json={"event_id": "x"}).status_code == 401
