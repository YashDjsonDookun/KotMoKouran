from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

import sqlite3

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.core.config import get_settings
from app.core.db import get_connection
from app.core.security import (
    constant_time_plain_equals,
    create_access_token,
    create_admin_access_token,
    hash_password,
    verify_password,
)
from app.streamlit_admin_auth import admin_password_from_env

router = APIRouter()


class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str


class AdminTokenBody(BaseModel):
    """Same value as Streamlit `KOTMOKOURAN_ADMIN_PASSWORD` and/or `KOTMOKOURAN_ADMIN_API_KEY`."""

    secret: str = Field(min_length=1, max_length=512)


class AdminTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


@router.post("/register", response_model=TokenResponse)
async def register(body: RegisterBody):
    settings = get_settings()
    pw = body.password
    if len(pw) < settings.auth.password_min_length:
        raise HTTPException(
            status_code=422,
            detail=f"Password must be at least {settings.auth.password_min_length} characters",
        )
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        raise HTTPException(
            status_code=422,
            detail="Password must include at least one letter and one number",
        )

    email_norm = body.email.lower().strip()
    user_id = uuid.uuid4().hex[:16]
    now = datetime.now(timezone.utc).isoformat()
    pw_hash = hash_password(body.password)

    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO users (user_id, email, password_hash, created_at, preferred_districts)
                   VALUES (?, ?, ?, ?, '[]')""",
                (user_id, email_norm, pw_hash, now),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Email already registered") from None

    token = create_access_token(user_id, email_norm)
    return TokenResponse(access_token=token, user_id=user_id, email=email_norm)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginBody):
    email_norm = body.email.lower().strip()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT user_id, email, password_hash FROM users WHERE email = ?",
            (email_norm,),
        ).fetchone()
    if row is None or not verify_password(row["password_hash"], body.password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(row["user_id"], row["email"])
    return TokenResponse(
        access_token=token,
        user_id=row["user_id"],
        email=row["email"],
    )


@router.post("/admin/token", response_model=AdminTokenResponse)
async def admin_token(body: AdminTokenBody):
    """Issue a short-lived admin JWT for `/docs` (Authorize) and HTTP clients.

    Send **`KOTMOKOURAN_ADMIN_PASSWORD`**, **`KOTMOKOURAN_ADMIN_API_KEY`**, or either if both are set.
    """
    settings = get_settings()
    pw = admin_password_from_env()
    key = settings.admin_api.api_key.get_secret_value().strip()
    if not pw and not key:
        raise HTTPException(
            status_code=503,
            detail="Set KOTMOKOURAN_ADMIN_PASSWORD and/or KOTMOKOURAN_ADMIN_API_KEY to mint admin tokens",
        )
    s = body.secret.strip()
    ok_pw = bool(pw and constant_time_plain_equals(s, pw))
    ok_key = bool(key and constant_time_plain_equals(s, key))
    if not ok_pw and not ok_key:
        raise HTTPException(status_code=401, detail="Invalid secret")

    token = create_admin_access_token()
    exp_sec = settings.admin_api.access_token_expire_minutes * 60
    return AdminTokenResponse(access_token=token, token_type="bearer", expires_in=exp_sec)
