from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

_ph = PasswordHasher()


def constant_time_plain_equals(a: str, b: str) -> bool:
    """Compare two strings in constant time using SHA-256 hex digests (same length)."""
    da = hashlib.sha256(a.encode("utf-8")).hexdigest().encode("ascii")
    db = hashlib.sha256(b.encode("utf-8")).hexdigest().encode("ascii")
    return hmac.compare_digest(da, db)


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(password_hash: str, plain: str) -> bool:
    try:
        _ph.verify(password_hash, plain)
        if _ph.check_needs_rehash(password_hash):
            # Caller may upgrade hash on next successful login
            pass
        return True
    except VerifyMismatchError:
        return False


def create_access_token(user_id: str, email: str) -> str:
    settings = get_settings()
    minutes = settings.auth.access_token_expire_minutes
    expire = datetime.now(UTC) + timedelta(minutes=minutes)
    payload = {
        "sub": user_id,
        "email": email,
        "typ": "user",
        "exp": expire,
    }
    secret = settings.auth.jwt_secret.get_secret_value()
    return jwt.encode(payload, secret, algorithm="HS256")


def create_admin_access_token() -> str:
    """JWT for admin JSON routes (`typ: admin`). Same signing secret as user tokens."""
    settings = get_settings()
    minutes = settings.admin_api.access_token_expire_minutes
    expire = datetime.now(UTC) + timedelta(minutes=minutes)
    payload = {
        "sub": "admin",
        "typ": "admin",
        "exp": expire,
    }
    secret = settings.auth.jwt_secret.get_secret_value()
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    secret = settings.auth.jwt_secret.get_secret_value()
    return jwt.decode(token, secret, algorithms=["HS256"])
