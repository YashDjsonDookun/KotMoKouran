from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.engine.status import compute_status, mark_cleared_events
from app.models.outage import OutageStatus


class TestComputeStatus:
    def test_active_outage(self):
        now = datetime(2026, 3, 28, 15, 0, tzinfo=timezone.utc)
        start = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        end = datetime(2026, 3, 28, 16, 0, tzinfo=timezone.utc)
        assert compute_status(start, end, now) == OutageStatus.ACTIVE

    def test_upcoming_outage(self):
        now = datetime(2026, 3, 28, 10, 0, tzinfo=timezone.utc)
        start = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        end = datetime(2026, 3, 28, 16, 0, tzinfo=timezone.utc)
        assert compute_status(start, end, now) == OutageStatus.UPCOMING

    def test_cleared_outage(self):
        now = datetime(2026, 3, 28, 18, 0, tzinfo=timezone.utc)
        start = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        end = datetime(2026, 3, 28, 16, 0, tzinfo=timezone.utc)
        assert compute_status(start, end, now) == OutageStatus.CLEARED

    def test_no_start_time(self):
        assert compute_status(None, None) == OutageStatus.UPCOMING

    def test_no_end_time_and_started(self):
        now = datetime(2026, 3, 28, 15, 0, tzinfo=timezone.utc)
        start = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        assert compute_status(start, None, now) == OutageStatus.ACTIVE

    def test_exactly_at_start(self):
        t = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        assert compute_status(t, t + timedelta(hours=2), t) == OutageStatus.ACTIVE

    def test_exactly_at_end(self):
        start = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        end = datetime(2026, 3, 28, 16, 0, tzinfo=timezone.utc)
        assert compute_status(start, end, end) == OutageStatus.ACTIVE


class TestMarkClearedEvents:
    def test_clears_missing_events(self, memory_db):
        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality, status)
               VALUES ('e1', 'ceb', 'Moka', 'Dag', 'active')"""
        )
        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality, status)
               VALUES ('e2', 'ceb', 'Flacq', 'CF', 'upcoming')"""
        )
        cleared = mark_cleared_events(memory_db, {"e1"})
        assert cleared == 1

        row = memory_db.execute("SELECT status FROM outage_events WHERE event_id = 'e2'").fetchone()
        assert row["status"] == "cleared"

    def test_no_clear_when_all_present(self, memory_db):
        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality, status)
               VALUES ('e1', 'ceb', 'Moka', 'Dag', 'active')"""
        )
        cleared = mark_cleared_events(memory_db, {"e1"})
        assert cleared == 0

    def test_skip_clear_when_identity_matches_fetch(self, memory_db):
        """event_id can change while the same outage row is still on the source page."""
        from app.models.outage import outage_identity_fingerprint

        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality,
               street_normalized, street_text_raw, start_time, status)
               VALUES ('legacy_id', 'ceb_mu', 'Moka', 'Dagotiere',
               'Rue A', 'Rue A', '2026-03-28T14:00:00+04:00', 'active')"""
        )
        fp = outage_identity_fingerprint(
            "Moka", "Dagotiere", "Rue A", "Rue A", "2026-03-28T14:00:00+04:00"
        )
        cleared = mark_cleared_events(
            memory_db,
            {"new_key_on_page"},
            fetch_identity_fingerprints=frozenset([fp]),
        )
        assert cleared == 0
        row = memory_db.execute(
            "SELECT status FROM outage_events WHERE event_id = 'legacy_id'"
        ).fetchone()
        assert row["status"] == "active"
