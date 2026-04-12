from __future__ import annotations

import pytest

from app.core.config import reset_settings
from app.core.security import (
    constant_time_plain_equals,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_constant_time_plain_equals():
    assert constant_time_plain_equals("a", "a")
    assert not constant_time_plain_equals("a", "b")


def test_hash_and_verify():
    h = hash_password("mysecret12")
    assert h != "mysecret12"
    assert verify_password(h, "mysecret12")
    assert not verify_password(h, "wrong")


def test_jwt_roundtrip(monkeypatch):
    monkeypatch.setenv(
        "KOTMOKOURAN_JWT_SECRET",
        "unit-test-jwt-secret-key-at-least-32-bytes-long!",
    )
    reset_settings()
    tok = create_access_token("uid1", "a@b.mu")
    payload = decode_access_token(tok)
    assert payload["sub"] == "uid1"
    assert payload["email"] == "a@b.mu"
