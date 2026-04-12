from __future__ import annotations

import sqlite3
from typing import Optional

from app.core.logging import get_logger
from app.models.outage import OutageEvent

logger = get_logger("engine.dedup")


class DedupResult:
    def __init__(self):
        self.new_events: list[OutageEvent] = []
        self.updated_events: list[tuple[OutageEvent, dict]] = []
        self.unchanged_events: list[OutageEvent] = []

    @property
    def total(self) -> int:
        return len(self.new_events) + len(self.updated_events) + len(self.unchanged_events)

    @property
    def active_event_ids(self) -> set[str]:
        """event_id values tied to the current source page after deduplication."""
        ids: set[str] = {e.event_id for e in self.new_events}
        ids |= {e.event_id for e, _ in self.updated_events}
        ids |= {e.event_id for e in self.unchanged_events}
        return ids


def find_existing_event(
    conn: sqlite3.Connection, event_id: str
) -> Optional[dict]:
    cursor = conn.execute(
        "SELECT * FROM outage_events WHERE event_id = ?", (event_id,)
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(row)


def detect_material_changes(existing: dict, candidate: OutageEvent) -> dict[str, tuple]:
    """Return dict of field -> (old_value, new_value) for material changes."""
    changes: dict[str, tuple] = {}

    field_map = {
        "street_normalized": candidate.street_normalized,
        "start_time": candidate.start_time.isoformat() if candidate.start_time else None,
        "end_time_expected": candidate.end_time_expected.isoformat() if candidate.end_time_expected else None,
        "locality": candidate.locality,
    }

    for field, new_val in field_map.items():
        old_val = existing.get(field, "")
        new_str = str(new_val) if new_val else ""
        old_str = str(old_val) if old_val else ""
        if new_str != old_str:
            changes[field] = (old_str, new_str)

    return changes


def deduplicate(
    conn: sqlite3.Connection, candidates: list[OutageEvent]
) -> DedupResult:
    result = DedupResult()

    # Assign keys then collapse duplicate keys within this fetch (same logical row
    # repeated, or parser overlap) so we never attempt two INSERTs for one event_id.
    by_key: dict[str, OutageEvent] = {}
    for candidate in candidates:
        candidate.event_id = candidate.compute_event_key()
        if candidate.event_id not in by_key:
            by_key[candidate.event_id] = candidate
    candidates = list(by_key.values())

    ids = [c.event_id for c in candidates]
    existing_map: dict[str, dict] = {}
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT * FROM outage_events WHERE event_id IN ({placeholders})", chunk
        ).fetchall()
        for row in rows:
            existing_map[row["event_id"]] = dict(row)

    for candidate in candidates:
        existing = existing_map.get(candidate.event_id)
        if existing is None:
            result.new_events.append(candidate)
        else:
            changes = detect_material_changes(existing, candidate)
            if changes:
                result.updated_events.append((candidate, changes))
            else:
                result.unchanged_events.append(candidate)

    logger.info(
        "dedup_complete",
        new=len(result.new_events),
        updated=len(result.updated_events),
        unchanged=len(result.unchanged_events),
    )
    return result
