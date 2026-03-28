from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.core.db import get_connection
from app.core.logging import get_logger
from app.matching.engine import match_address_against_events
from app.models.address import SavedAddress

logger = get_logger("matching.runner")


def run_matching() -> int:
    """Run address matching for all active saved addresses."""
    total_matches = 0

    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM saved_addresses WHERE active = 1"
        )
        addresses = cursor.fetchall()

        if not addresses:
            return 0

        addr_ids = [row["address_id"] for row in addresses]
        if addr_ids:
            placeholders = ",".join("?" for _ in addr_ids)
            conn.execute(
                f"UPDATE address_matches SET is_currently_relevant = 0 WHERE address_id IN ({placeholders})",
                addr_ids,
            )

        for addr_row in addresses:
            addr = SavedAddress(
                address_id=addr_row["address_id"],
                user_id=addr_row["user_id"],
                label=addr_row["label"],
                full_address_raw=addr_row["full_address_raw"],
                district=addr_row["district"] or "",
                locality=addr_row["locality"] or "",
                street=addr_row["street"] or "",
            )

            matches = match_address_against_events(conn, addr)

            for match in matches:
                match.match_id = uuid.uuid4().hex[:16]
                match.computed_at = datetime.now(timezone.utc)
                conn.execute(
                    """INSERT OR REPLACE INTO address_matches
                       (match_id, address_id, event_id, match_confidence,
                        match_reason, is_currently_relevant, computed_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        match.match_id, match.address_id, match.event_id,
                        match.match_confidence, match.match_reason,
                        1, match.computed_at.isoformat(),
                    ),
                )
                total_matches += 1

    logger.info("matching_complete", addresses=len(addresses), matches=total_matches)
    return total_matches
