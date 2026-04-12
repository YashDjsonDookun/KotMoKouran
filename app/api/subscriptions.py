from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_current_user_id
from app.core.db import get_connection

router = APIRouter()


class SubscriptionCreate(BaseModel):
    address_id: str
    channel: Literal["email", "telegram", "webhook"]
    recipient: str
    quiet_hours_start: str = ""
    quiet_hours_end: str = ""


class SubscriptionPatch(BaseModel):
    enabled: bool


@router.get("")
async def list_subscriptions(user_id: str = Depends(get_current_user_id)):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT s.subscription_id, s.user_id, s.address_id, s.channel, s.recipient,
                   s.enabled, s.quiet_hours_start, s.quiet_hours_end, s.created_at,
                   a.label AS address_label
            FROM alert_subscriptions s
            LEFT JOIN saved_addresses a ON s.address_id = a.address_id
            WHERE s.user_id = ?
            ORDER BY s.created_at DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("")
async def create_subscription(
    body: SubscriptionCreate,
    user_id: str = Depends(get_current_user_id),
):
    sub_id = uuid.uuid4().hex[:16]
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        addr = conn.execute(
            """SELECT address_id FROM saved_addresses
               WHERE address_id = ? AND user_id = ? AND active = 1""",
            (body.address_id, user_id),
        ).fetchone()
        if not addr:
            raise HTTPException(status_code=404, detail="Address not found")

        conn.execute(
            """INSERT INTO alert_subscriptions
               (subscription_id, user_id, address_id, channel, recipient,
                enabled, quiet_hours_start, quiet_hours_end, created_at)
               VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)""",
            (sub_id, user_id, body.address_id, body.channel, body.recipient,
             body.quiet_hours_start, body.quiet_hours_end, now),
        )

    return {
        "subscription_id": sub_id,
        "address_id": body.address_id,
        "channel": body.channel,
        "recipient": body.recipient,
        "enabled": True,
    }


@router.get("/{subscription_id}")
async def get_subscription(
    subscription_id: str,
    user_id: str = Depends(get_current_user_id),
):
    with get_connection() as conn:
        row = conn.execute(
            """SELECT * FROM alert_subscriptions
               WHERE subscription_id = ? AND user_id = ?""",
            (subscription_id, user_id),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Subscription not found")
    return dict(row)


@router.patch("/{subscription_id}")
async def patch_subscription(
    subscription_id: str,
    body: SubscriptionPatch,
    user_id: str = Depends(get_current_user_id),
):
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE alert_subscriptions SET enabled = ?
               WHERE subscription_id = ? AND user_id = ?""",
            (1 if body.enabled else 0, subscription_id, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Subscription not found")
        row = conn.execute(
            """SELECT * FROM alert_subscriptions
               WHERE subscription_id = ? AND user_id = ?""",
            (subscription_id, user_id),
        ).fetchone()
    return dict(row)


@router.delete("/{subscription_id}")
async def delete_subscription(
    subscription_id: str,
    user_id: str = Depends(get_current_user_id),
):
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE alert_subscriptions SET enabled = 0
               WHERE subscription_id = ? AND user_id = ?""",
            (subscription_id, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Subscription not found")
    return {"status": "disabled"}
