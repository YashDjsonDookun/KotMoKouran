"""Public metadata: data freshness, scheduler hints, outage counts."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.db import get_connection

router = APIRouter()


def _parse_iso(s: str | None) -> datetime | None:
    if not s or not str(s).strip():
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).isoformat()


@router.get("")
async def app_meta() -> dict[str, Any]:
    settings = get_settings()
    now = datetime.now(UTC)
    fast_poll = settings.scheduler.fast_poll_minutes
    medium_poll = settings.scheduler.medium_poll_minutes

    last_fetch: dict[str, Any] | None = None
    last_pipeline: dict[str, Any] | None = None
    outage_counts = {"active": 0, "upcoming": 0, "cleared": 0}

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT fetched_at, http_status, duration_ms, error_text, url, content_hash
            FROM source_fetches
            ORDER BY fetched_at DESC
            LIMIT 1
            """
        ).fetchone()
        if row:
            last_fetch = dict(row)

        prow = conn.execute(
            """
            SELECT run_id, job_id, started_at, finished_at, status,
                   records_processed, errors, notes
            FROM job_runs
            WHERE job_id = 'fast_poll'
            ORDER BY COALESCE(finished_at, started_at) DESC
            LIMIT 1
            """
        ).fetchone()
        if prow:
            last_pipeline = dict(prow)

        crow = conn.execute(
            """
            SELECT
              SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) AS active,
              SUM(CASE WHEN status = 'upcoming' THEN 1 ELSE 0 END) AS upcoming,
              SUM(CASE WHEN status = 'cleared' THEN 1 ELSE 0 END) AS cleared
            FROM outage_events
            """
        ).fetchone()
        if crow:
            outage_counts = {
                "active": int(crow["active"] or 0),
                "upcoming": int(crow["upcoming"] or 0),
                "cleared": int(crow["cleared"] or 0),
            }

    next_est: str | None = None
    anchor: datetime | None = None
    if last_pipeline:
        anchor = _parse_iso(last_pipeline.get("finished_at")) or _parse_iso(
            last_pipeline.get("started_at")
        )
    if anchor is None and last_fetch:
        anchor = _parse_iso(last_fetch.get("fetched_at"))
    if anchor is not None:
        nxt = anchor + timedelta(minutes=fast_poll)
        next_est = _iso_utc(nxt) if nxt > now else _iso_utc(now + timedelta(minutes=fast_poll))

    return {
        "server_time_utc": now.isoformat(),
        "app": {
            "name": settings.app.name,
            "version": settings.app.version,
            "timezone": settings.app.timezone,
        },
        "scheduler": {
            "fast_poll_minutes": fast_poll,
            "medium_poll_minutes": medium_poll,
        },
        "last_source_fetch": last_fetch,
        "last_pipeline_run": last_pipeline,
        "next_data_check_estimate_utc": next_est,
        "outage_counts": outage_counts,
    }
