from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.models.outage import OutageIdentityFingerprint, OutageStatus, outage_identity_fingerprint_from_row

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
    *,
    fetch_identity_fingerprints: frozenset[OutageIdentityFingerprint] | None = None,
) -> int:
    """Mark events as cleared if they are no longer in the active set.

    When ``fetch_identity_fingerprints`` is set, rows whose identity still matches
    the current fetch are kept active even if ``event_id`` changed (e.g. key algorithm updates).
    """
    now = datetime.now(timezone.utc).isoformat()

    cursor = conn.execute(
        "SELECT event_id FROM outage_events WHERE status IN ('active', 'upcoming')"
    )
    existing_active = {row["event_id"] for row in cursor.fetchall()}

    to_clear = existing_active - active_event_ids
    if fetch_identity_fingerprints is not None and to_clear:
        to_clear = _event_ids_still_missing_after_identity_check(
            conn, to_clear, fetch_identity_fingerprints
        )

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


def _event_ids_still_missing_after_identity_check(
    conn: sqlite3.Connection,
    candidate_ids: set[str],
    fetch_identity_fingerprints: frozenset[OutageIdentityFingerprint],
) -> set[str]:
    """Drop candidates whose outage identity still appears in the current fetch."""
    if not candidate_ids:
        return candidate_ids
    still_clear: set[str] = set()
    ids_list = list(candidate_ids)
    for i in range(0, len(ids_list), 500):
        chunk = ids_list[i : i + 500]
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"""SELECT event_id, district, locality, street_normalized, street_text_raw, start_time
                FROM outage_events WHERE event_id IN ({placeholders})""",
            chunk,
        ).fetchall()
        for row in rows:
            fp = outage_identity_fingerprint_from_row(dict(row))
            if fp in fetch_identity_fingerprints:
                logger.debug(
                    "skip_clear_identity_match",
                    event_id=row["event_id"],
                )
                continue
            still_clear.add(row["event_id"])
    return still_clear
