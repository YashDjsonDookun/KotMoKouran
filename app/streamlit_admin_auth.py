"""Environment-driven password gate for the Streamlit admin UI."""

from __future__ import annotations

import os

from app.core.security import constant_time_plain_equals


def admin_password_from_env() -> str | None:
    """Plain-text admin password from env, or None if unset/blank."""
    p = os.environ.get("KOTMOKOURAN_ADMIN_PASSWORD", "").strip()
    return p or None


def admin_require_password_enabled() -> bool:
    """If True, the admin app must not run without KOTMOKOURAN_ADMIN_PASSWORD set."""
    v = os.environ.get("KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD", "").strip().lower()
    return v in ("1", "true", "yes", "on")


def verify_admin_password(attempt: str, stored_plain: str) -> bool:
    return constant_time_plain_equals(attempt, stored_plain)
