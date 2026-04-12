from __future__ import annotations

import os
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.security import constant_time_plain_equals, decode_access_token
from app.streamlit_admin_auth import admin_password_from_env

_bearer = HTTPBearer(auto_error=False)
_admin_bearer = HTTPBearer(auto_error=False, description="Admin JWT from POST /auth/admin/token")


def _admin_api_key_required_by_env() -> bool:
    v = os.environ.get("KOTMOKOURAN_ADMIN_REQUIRE_API_KEY", "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _admin_protection_enabled(settings) -> bool:
    """True if admin JSON routes should require auth (password and/or API key configured)."""
    key = settings.admin_api.api_key.get_secret_value().strip()
    return bool(key or admin_password_from_env())


def _valid_admin_bearer(token: str) -> bool:
    try:
        payload = decode_access_token(token)
        return payload.get("typ") == "admin"
    except jwt.PyJWTError:
        return False


async def verify_admin_access(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(_admin_bearer),
    ] = None,
    x_admin_api_key: Annotated[str | None, Header(alias="X-Admin-Api-Key")] = None,
) -> None:
    """Bearer admin JWT (from POST /auth/admin/token) and/or X-Admin-Api-Key when configured."""
    settings = get_settings()
    expected_key = settings.admin_api.api_key.get_secret_value().strip()
    admin_pw = admin_password_from_env()
    protected = _admin_protection_enabled(settings)

    if _admin_api_key_required_by_env() and not expected_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "KOTMOKOURAN_ADMIN_REQUIRE_API_KEY is set but "
                "KOTMOKOURAN_ADMIN_API_KEY is missing"
            ),
        )

    if not protected:
        return

    if credentials and credentials.scheme.lower() == "bearer":
        if _valid_admin_bearer(credentials.credentials):
            return

    if expected_key and x_admin_api_key is not None:
        if constant_time_plain_equals(x_admin_api_key, expected_key):
            return

    if admin_pw and not expected_key:
        raise HTTPException(
            status_code=401,
            detail="Use Bearer admin token from POST /auth/admin/token (Authorize in /docs)",
        )

    raise HTTPException(
        status_code=401,
        detail="Invalid or missing admin auth (Bearer admin JWT or X-Admin-Api-Key)",
    )


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_access_token(credentials.credentials)
        if payload.get("typ") == "admin":
            raise HTTPException(
                status_code=403,
                detail="Admin token cannot access user routes; use /auth/login for the app",
            )
        user_id = payload.get("sub")
        if not user_id or not isinstance(user_id, str):
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from None
