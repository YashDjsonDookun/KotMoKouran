from __future__ import annotations

from app.streamlit_admin_auth import (
    admin_password_from_env,
    admin_require_password_enabled,
    verify_admin_password,
)


def test_verify_admin_password():
    assert verify_admin_password("secret", "secret") is True
    assert verify_admin_password("secret", "other") is False
    assert verify_admin_password("", "") is True


def test_admin_password_from_env(monkeypatch):
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_PASSWORD", raising=False)
    assert admin_password_from_env() is None
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_PASSWORD", "  x  ")
    assert admin_password_from_env() == "x"


def test_admin_require_password_enabled(monkeypatch):
    monkeypatch.delenv("KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD", raising=False)
    assert admin_require_password_enabled() is False
    monkeypatch.setenv("KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD", "1")
    assert admin_require_password_enabled() is True
