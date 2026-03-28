from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.models.outage import OutageEvent, EventVersion

logger = get_logger("engine.versioning")


def create_version(
    conn: sqlite3.Connection,
    event: OutageEvent,
    changed_fields: dict[str, tuple],
    raw_reference_path: str = "",
) -> EventVersion:
    now = datetime.now(timezone.utc)
    version = EventVersion(
        version_id=uuid.uuid4().hex[:16],
        event_id=event.event_id,
        seen_at=now,
        raw_hash=event.record_hash,
        normalized_hash=event.compute_record_hash(),
        changed_fields=", ".join(changed_fields.keys()) if changed_fields else "initial",
        raw_reference_path=raw_reference_path,
    )

    conn.execute(
        """INSERT INTO event_versions
           (version_id, event_id, seen_at, raw_hash, normalized_hash, changed_fields, raw_reference_path)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            version.version_id,
            version.event_id,
            version.seen_at.isoformat(),
            version.raw_hash,
            version.normalized_hash,
            version.changed_fields,
            version.raw_reference_path,
        ),
    )

    logger.debug(
        "version_created",
        version_id=version.version_id,
        event_id=version.event_id,
        changed=version.changed_fields,
    )
    return version
