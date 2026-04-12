from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_current_user_id
from app.core.db import get_connection
from app.core.districts import MAX_PREFERRED_DISTRICTS, normalize_preferred_districts

router = APIRouter()


class UserProfile(BaseModel):
    user_id: str
    email: str
    preferred_districts: list[str]


class PreferencesPatch(BaseModel):
    preferred_districts: list[str] = Field(
        default_factory=list,
        max_length=MAX_PREFERRED_DISTRICTS,
    )


@router.get("/me", response_model=UserProfile)
async def get_me(user_id: str = Depends(get_current_user_id)):
    with get_connection() as conn:
        row = conn.execute(
            """SELECT user_id, email, preferred_districts FROM users WHERE user_id = ?""",
            (user_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    raw = row["preferred_districts"] or "[]"
    try:
        parsed = json.loads(raw)
        districts = normalize_preferred_districts(
            [str(x) for x in parsed] if isinstance(parsed, list) else []
        )
    except (json.JSONDecodeError, TypeError):
        districts = []
    return UserProfile(
        user_id=row["user_id"],
        email=row["email"],
        preferred_districts=districts,
    )


@router.patch("/me", response_model=UserProfile)
async def patch_me(
    body: PreferencesPatch,
    user_id: str = Depends(get_current_user_id),
):
    normalized = normalize_preferred_districts(body.preferred_districts)
    payload = json.dumps(normalized)
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE users SET preferred_districts = ? WHERE user_id = ?""",
            (payload, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="User not found")
        row = conn.execute(
            "SELECT user_id, email FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    assert row is not None
    return UserProfile(
        user_id=row["user_id"],
        email=row["email"],
        preferred_districts=normalized,
    )
