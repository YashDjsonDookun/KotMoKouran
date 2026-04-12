from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.db import get_connection


def test_create_and_list_address(client: TestClient, auth_headers: dict[str, str], api_env):
    resp = client.post(
        "/addresses",
        json={
            "label": "Home",
            "full_address_raw": "Dagotiere, Moka",
            "district": "Moka",
            "locality": "Dagotiere",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["address_id"] != ""
    assert data["label"] == "Home"

    resp = client.get("/addresses", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_addresses_require_auth(client: TestClient):
    assert client.get("/addresses").status_code == 401
    assert client.post("/addresses", json={"full_address_raw": "x"}).status_code == 401


def test_delete_address(client: TestClient, auth_headers: dict[str, str]):
    resp = client.post(
        "/addresses",
        json={"label": "Delete Me", "full_address_raw": "Test"},
        headers=auth_headers,
    )
    addr_id = resp.json()["address_id"]

    resp = client.delete(f"/addresses/{addr_id}", headers=auth_headers)
    assert resp.status_code == 200


def test_match_address(client: TestClient, api_env):
    with get_connection(api_env) as conn:
        conn.execute(
            """INSERT INTO outage_events
               (event_id, source_id, district, locality, street_normalized, status)
               VALUES ('e1', 'ceb', 'Moka', 'Dagotiere', 'Providence Melrose', 'active')"""
        )

    resp = client.post(
        "/addresses/match",
        json={
            "full_address_raw": "Dagotiere, Moka",
            "district": "Moka",
            "locality": "Dagotiere",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "matches" in data
    assert "outages" in data
