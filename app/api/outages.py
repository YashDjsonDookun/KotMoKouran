from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.core.db import get_connection

router = APIRouter()


def _display_time_from_row(start: str | None, end: str | None) -> str:
    """Match OutageEvent.display_time when SQLite row has no display_time column."""
    if not start or not end:
        return ""
    try:
        s = datetime.fromisoformat(start.replace("Z", "+00:00"))
        e = datetime.fromisoformat(end.replace("Z", "+00:00"))
        return f"{s.strftime('%Y-%m-%d %H:%M')} - {e.strftime('%H:%M')}"
    except ValueError:
        return ""


def augment_outage_sql_dict(d: dict) -> dict:
    out = dict(d)
    if not out.get("display_time"):
        dt = _display_time_from_row(out.get("start_time"), out.get("end_time_expected"))
        if dt:
            out["display_time"] = dt
    return out


@router.get("/cleared/recent")
async def cleared_recent(
    hours: int = Query(48, ge=1, le=168, description="Look back window in hours"),
):
    """Recently cleared outages (for 'was my area affected?')."""
    cutoff = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM outage_events
            WHERE status = 'cleared'
              AND cleared_at IS NOT NULL
              AND cleared_at >= ?
            ORDER BY cleared_at DESC
            LIMIT 50
            """,
            (cutoff,),
        ).fetchall()
    return [augment_outage_sql_dict(dict(r)) for r in rows]


@router.get("/active")
async def active_outages():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM outage_events WHERE status = 'active' ORDER BY start_time"
        ).fetchall()
    return [augment_outage_sql_dict(dict(r)) for r in rows]


@router.get("/upcoming")
async def upcoming_outages():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM outage_events WHERE status = 'upcoming' ORDER BY start_time"
        ).fetchall()
    return [augment_outage_sql_dict(dict(r)) for r in rows]


@router.get("/search")
async def search_outages(
    district: str | None = Query(None),
    locality: str | None = Query(None),
    outage_type: str | None = Query(None, alias="type"),
    status: str | None = Query(None),
):
    conditions = []
    params = []

    if district:
        conditions.append("district = ?")
        params.append(district)
    if locality:
        conditions.append("locality LIKE ?")
        params.append(f"%{locality}%")
    if outage_type:
        conditions.append("outage_type = ?")
        params.append(outage_type)
    if status:
        conditions.append("status = ?")
        params.append(status)

    where = " AND ".join(conditions) if conditions else "1=1"
    query = f"SELECT * FROM outage_events WHERE {where} ORDER BY start_time"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [augment_outage_sql_dict(dict(r)) for r in rows]


@router.get("/{event_id}")
async def get_outage(event_id: str):
    with get_connection() as conn:
        event = conn.execute(
            "SELECT * FROM outage_events WHERE event_id = ?", (event_id,)
        ).fetchone()

        versions = conn.execute(
            "SELECT * FROM event_versions WHERE event_id = ? ORDER BY seen_at DESC",
            (event_id,),
        ).fetchall()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return {
        "event": augment_outage_sql_dict(dict(event)),
        "versions": [dict(v) for v in versions],
    }
