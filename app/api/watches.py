from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_current_user_id
from app.api.outages import augment_outage_sql_dict
from app.core.db import get_connection

router = APIRouter()


class WatchCreate(BaseModel):
    event_id: str


class WatchedOutage(BaseModel):
    watch_id: str
    event_id: str
    created_at: str
    event: dict | None = None


@router.get("", response_model=list[WatchedOutage])
async def list_watches(user_id: str = Depends(get_current_user_id)):
    out: list[WatchedOutage] = []
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT watch_id, event_id, created_at FROM watched_events
               WHERE user_id = ? ORDER BY created_at DESC""",
            (user_id,),
        ).fetchall()
        for r in rows:
            ev_row = conn.execute(
                "SELECT * FROM outage_events WHERE event_id = ?",
                (r["event_id"],),
            ).fetchone()
            ev = augment_outage_sql_dict(dict(ev_row)) if ev_row else None
            out.append(
                WatchedOutage(
                    watch_id=r["watch_id"],
                    event_id=r["event_id"],
                    created_at=r["created_at"],
                    event=ev,
                )
            )
    return out


@router.post("", response_model=WatchedOutage)
async def add_watch(
    body: WatchCreate,
    user_id: str = Depends(get_current_user_id),
):
    event_id = (body.event_id or "").strip()
    if not event_id:
        raise HTTPException(status_code=422, detail="event_id required")
    now = datetime.now(UTC).isoformat()
    watch_id = uuid.uuid4().hex[:16]
    with get_connection() as conn:
        ev = conn.execute(
            "SELECT * FROM outage_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()
        if not ev:
            raise HTTPException(status_code=404, detail="Outage not found")
        try:
            conn.execute(
                """INSERT INTO watched_events (watch_id, user_id, event_id, created_at)
                   VALUES (?, ?, ?, ?)""",
                (watch_id, user_id, event_id, now),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Already watching this outage") from None
    ev_dict = augment_outage_sql_dict(dict(ev))
    return WatchedOutage(
        watch_id=watch_id,
        event_id=event_id,
        created_at=now,
        event=ev_dict,
    )


@router.delete("/{event_id}")
async def remove_watch(
    event_id: str,
    user_id: str = Depends(get_current_user_id),
):
    with get_connection() as conn:
        cur = conn.execute(
            """DELETE FROM watched_events WHERE user_id = ? AND event_id = ?""",
            (user_id, event_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Watch not found")
    return {"status": "removed"}
