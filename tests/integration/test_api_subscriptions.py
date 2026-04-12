from __future__ import annotations

from fastapi.testclient import TestClient


def _make_address(client: TestClient, headers: dict[str, str]) -> str:
    r = client.post(
        "/addresses",
        json={"label": "Home", "full_address_raw": "Dagotiere Moka"},
        headers=headers,
    )
    assert r.status_code == 200
    return r.json()["address_id"]


def test_create_subscription(client: TestClient, auth_headers: dict[str, str]):
    addr_id = _make_address(client, auth_headers)
    resp = client.post(
        "/subscriptions",
        json={
            "address_id": addr_id,
            "channel": "email",
            "recipient": "test@example.com",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["subscription_id"] != ""
    assert data["channel"] == "email"


def test_list_subscriptions(client: TestClient, auth_headers: dict[str, str]):
    addr_id = _make_address(client, auth_headers)
    client.post(
        "/subscriptions",
        json={
            "address_id": addr_id,
            "channel": "telegram",
            "recipient": "123456",
        },
        headers=auth_headers,
    )
    resp = client.get("/subscriptions", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_create_subscription_invalid_address(client: TestClient, auth_headers: dict[str, str]):
    resp = client.post(
        "/subscriptions",
        json={
            "address_id": "nonexistent",
            "channel": "email",
            "recipient": "test@example.com",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_patch_subscription_toggle(client: TestClient, auth_headers: dict[str, str]):
    addr_id = _make_address(client, auth_headers)
    r = client.post(
        "/subscriptions",
        json={
            "address_id": addr_id,
            "channel": "telegram",
            "recipient": "patchtoggle",
        },
        headers=auth_headers,
    )
    sid = r.json()["subscription_id"]
    r_off = client.patch(
        f"/subscriptions/{sid}",
        json={"enabled": False},
        headers=auth_headers,
    )
    assert r_off.status_code == 200
    assert r_off.json()["enabled"] in (0, False)
    r_on = client.patch(
        f"/subscriptions/{sid}",
        json={"enabled": True},
        headers=auth_headers,
    )
    assert r_on.status_code == 200
    assert r_on.json()["enabled"] in (1, True)


def test_patch_subscription_not_found(client: TestClient, auth_headers: dict[str, str]):
    resp = client.patch(
        "/subscriptions/nope",
        json={"enabled": True},
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_delete_subscription_not_found(client: TestClient, auth_headers: dict[str, str]):
    resp = client.delete("/subscriptions/nope", headers=auth_headers)
    assert resp.status_code == 404


def test_subscriptions_require_auth(client: TestClient):
    assert client.get("/subscriptions").status_code == 401
