from __future__ import annotations

from datetime import datetime, time, timezone

from app.alerts.dispatcher import _in_quiet_hours, _recently_sent


class TestQuietHours:
    def test_within_quiet_hours(self):
        sub = {"quiet_hours_start": "22:00", "quiet_hours_end": "06:00"}
        now = datetime(2026, 3, 28, 23, 30, tzinfo=timezone.utc)
        assert _in_quiet_hours(sub, now) is True

    def test_outside_quiet_hours(self):
        sub = {"quiet_hours_start": "22:00", "quiet_hours_end": "06:00"}
        now = datetime(2026, 3, 28, 12, 0, tzinfo=timezone.utc)
        assert _in_quiet_hours(sub, now) is False

    def test_no_quiet_hours_configured(self):
        sub = {"quiet_hours_start": "", "quiet_hours_end": ""}
        now = datetime(2026, 3, 28, 23, 30, tzinfo=timezone.utc)
        assert _in_quiet_hours(sub, now) is False

    def test_same_day_quiet_hours(self):
        sub = {"quiet_hours_start": "13:00", "quiet_hours_end": "15:00"}
        now = datetime(2026, 3, 28, 14, 0, tzinfo=timezone.utc)
        assert _in_quiet_hours(sub, now) is True


class TestRecentlySent:
    def test_no_previous_delivery(self, memory_db):
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is False

    def test_recent_delivery(self, memory_db):
        now = datetime.now(timezone.utc)
        memory_db.execute(
            """INSERT INTO alert_deliveries
               (alert_id, subscription_id, event_id, alert_type, sent_at, delivery_status)
               VALUES ('a1', 'sub1', 'evt1', 'new_active_outage', ?, 'sent')""",
            (now.isoformat(),),
        )
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is True

    def test_old_delivery(self, memory_db):
        old = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
        memory_db.execute(
            """INSERT INTO alert_deliveries
               (alert_id, subscription_id, event_id, alert_type, sent_at, delivery_status)
               VALUES ('a1', 'sub1', 'evt1', 'new_active_outage', ?, 'sent')""",
            (old.isoformat(),),
        )
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is False
