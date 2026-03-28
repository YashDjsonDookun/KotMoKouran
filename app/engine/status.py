from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.models.outage import OutageStatus

logger = get_logger("engine.status")


def compute_status(
    start_time: datetime | None,
    end_time: datetime | None,
    now: datetime | None = None,
) -> OutageStatus:
    if now is None:
        now = datetime.now(timezone.utc)

    if start_time is None:
        return OutageStatus.UPCOMING

    if start_time > now:
        return OutageStatus.UPCOMING

    if end_time is not None and now > end_time:
        return OutageStatus.CLEARED

    return OutageStatus.ACTIVE


def mark_cleared_events(
    conn: sqlite3.Connection,
    active_event_ids: set[str],
) -> int:
    """Mark events as cleared if they are no longer in the active set."""
    now = datetime.now(timezone.utc).isoformat()

    cursor = conn.execute(
        "SELECT event_id FROM outage_events WHERE status IN ('active', 'upcoming')"
    )
    existing_active = {row["event_id"] for row in cursor.fetchall()}

    to_clear = existing_active - active_event_ids

    cleared_count = len(to_clear)
    if to_clear:
        to_clear_list = list(to_clear)
        for i in range(0, len(to_clear_list), 500):
            chunk = to_clear_list[i:i + 500]
            placeholders = ",".join("?" for _ in chunk)
            conn.execute(
                f"UPDATE outage_events SET status = ?, cleared_at = ? WHERE event_id IN ({placeholders})",
                [OutageStatus.CLEARED.value, now, *chunk],
            )

    if cleared_count:
        logger.info("events_cleared", count=cleared_count)

    return cleared_count
