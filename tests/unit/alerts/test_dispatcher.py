from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.alerts.dispatcher import (
    _dispatch_watch_emails,
    _in_quiet_hours,
    _recently_sent,
    _watch_recently_sent,
    dispatch_alerts,
)
from app.models.alert import AlertType


class TestQuietHours:
    def test_within_quiet_hours(self):
        sub = {"quiet_hours_start": "22:00", "quiet_hours_end": "06:00"}
        now = datetime(2026, 3, 28, 23, 30, tzinfo=UTC)
        assert _in_quiet_hours(sub, now) is True

    def test_outside_quiet_hours(self):
        sub = {"quiet_hours_start": "22:00", "quiet_hours_end": "06:00"}
        now = datetime(2026, 3, 28, 12, 0, tzinfo=UTC)
        assert _in_quiet_hours(sub, now) is False

    def test_no_quiet_hours_configured(self):
        sub = {"quiet_hours_start": "", "quiet_hours_end": ""}
        now = datetime(2026, 3, 28, 23, 30, tzinfo=UTC)
        assert _in_quiet_hours(sub, now) is False

    def test_same_day_quiet_hours(self):
        sub = {"quiet_hours_start": "13:00", "quiet_hours_end": "15:00"}
        now = datetime(2026, 3, 28, 14, 0, tzinfo=UTC)
        assert _in_quiet_hours(sub, now) is True


class TestRecentlySent:
    def test_no_previous_delivery(self, memory_db):
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is False

    def test_recent_delivery(self, memory_db):
        now = datetime.now(UTC)
        memory_db.execute(
            """INSERT INTO alert_deliveries
               (alert_id, subscription_id, event_id, alert_type, sent_at, delivery_status)
               VALUES ('a1', 'sub1', 'evt1', 'new_active_outage', ?, 'sent')""",
            (now.isoformat(),),
        )
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is True

    def test_old_delivery(self, memory_db):
        old = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        memory_db.execute(
            """INSERT INTO alert_deliveries
               (alert_id, subscription_id, event_id, alert_type, sent_at, delivery_status)
               VALUES ('a1', 'sub1', 'evt1', 'new_active_outage', ?, 'sent')""",
            (old.isoformat(),),
        )
        assert _recently_sent(memory_db, "sub1", "evt1", 60) is False


class TestWatchRecent:
    def test_no_previous_watch_send(self, memory_db):
        assert _watch_recently_sent(memory_db, "u1", "evt1", 60) is False

    def test_recent_watch_send(self, memory_db):
        now = datetime.now(UTC)
        memory_db.execute(
            """INSERT INTO watch_notification_log
               (log_id, user_id, event_id, alert_type, sent_at)
               VALUES ('w1', 'u1', 'evt1', 'new_active_outage', ?)""",
            (now.isoformat(),),
        )
        assert _watch_recently_sent(memory_db, "u1", "evt1", 60) is True


def _settings_watch(
    *,
    email_enabled: bool = True,
    quiet_start: str = "",
    quiet_end: str = "",
) -> SimpleNamespace:
    return SimpleNamespace(
        email=SimpleNamespace(enabled=email_enabled),
        alerts=SimpleNamespace(
            cooldown_minutes=60,
            quiet_hours_start=quiet_start,
            quiet_hours_end=quiet_end,
        ),
        project_root=Path("/tmp"),
        paths=SimpleNamespace(state_dir="state"),
    )


def _seed_user_event_watch(conn, *, user_id: str = "u1", event_id: str = "evt1") -> None:
    conn.execute(
        """INSERT INTO users (user_id, email, password_hash, created_at, preferred_districts)
           VALUES (?, 'w@test.mu', 'h', '2026-01-01T00:00:00+00:00', '[]')""",
        (user_id,),
    )
    conn.execute(
        """INSERT INTO outage_events
           (event_id, source_id, district, locality, status)
           VALUES (?, 'ceb', 'Moka', 'X', 'active')""",
        (event_id,),
    )
    conn.execute(
        """INSERT INTO watched_events (watch_id, user_id, event_id, created_at)
           VALUES ('watch1', ?, ?, '2026-01-01T00:00:00+00:00')""",
        (user_id, event_id),
    )


class TestDispatchWatchEmails:
    def test_sends_and_logs_when_enabled(self, memory_db, monkeypatch):
        _seed_user_event_watch(memory_db)
        memory_db.commit()

        sent: list[str] = []

        def fake_email(recipient: str, alert_type: AlertType, event_data: dict) -> str:
            sent.append(recipient)
            return "sent"

        monkeypatch.setattr("app.alerts.email.send_email_alert", fake_email)
        now = datetime(2026, 6, 1, 14, 0, tzinfo=UTC)
        n = _dispatch_watch_emails(
            memory_db,
            "evt1",
            AlertType.NEW_ACTIVE_OUTAGE,
            {"district": "Moka"},
            _settings_watch(),
            set(),
            now,
        )
        assert n == 1
        assert sent == ["w@test.mu"]
        row = memory_db.execute(
            "SELECT COUNT(*) AS c FROM watch_notification_log WHERE user_id = 'u1'"
        ).fetchone()
        assert row["c"] == 1

    def test_skips_when_email_disabled(self, memory_db, monkeypatch):
        _seed_user_event_watch(memory_db)
        memory_db.commit()
        monkeypatch.setattr(
            "app.alerts.email.send_email_alert",
            lambda *a, **k: pytest.fail("email should not be called"),
        )
        now = datetime(2026, 6, 1, 14, 0, tzinfo=UTC)
        n = _dispatch_watch_emails(
            memory_db,
            "evt1",
            AlertType.NEW_ACTIVE_OUTAGE,
            {},
            _settings_watch(email_enabled=False),
            set(),
            now,
        )
        assert n == 0

    def test_skips_user_already_notified_via_subscription(self, memory_db, monkeypatch):
        _seed_user_event_watch(memory_db)
        memory_db.commit()
        monkeypatch.setattr("app.alerts.email.send_email_alert", lambda *a, **k: "sent")
        now = datetime(2026, 6, 1, 14, 0, tzinfo=UTC)
        n = _dispatch_watch_emails(
            memory_db,
            "evt1",
            AlertType.NEW_ACTIVE_OUTAGE,
            {},
            _settings_watch(),
            {"u1"},
            now,
        )
        assert n == 0
        row = memory_db.execute("SELECT COUNT(*) AS c FROM watch_notification_log").fetchone()
        assert row["c"] == 0

    def test_no_log_when_email_returns_disabled(self, memory_db, monkeypatch):
        _seed_user_event_watch(memory_db)
        memory_db.commit()
        monkeypatch.setattr("app.alerts.email.send_email_alert", lambda *a, **k: "disabled")
        now = datetime(2026, 6, 1, 14, 0, tzinfo=UTC)
        n = _dispatch_watch_emails(
            memory_db,
            "evt1",
            AlertType.NEW_ACTIVE_OUTAGE,
            {},
            _settings_watch(),
            set(),
            now,
        )
        assert n == 0
        row = memory_db.execute("SELECT COUNT(*) AS c FROM watch_notification_log").fetchone()
        assert row["c"] == 0


@contextmanager
def _cm_conn(c):
    try:
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise


def test_dispatch_alerts_runs_watch_path_without_subscriptions(memory_db, monkeypatch):
    _seed_user_event_watch(memory_db, user_id="u2", event_id="evt2")
    memory_db.commit()

    monkeypatch.setattr(
        "app.alerts.dispatcher.get_connection",
        lambda *_a, **_kw: _cm_conn(memory_db),
    )
    monkeypatch.setattr("app.alerts.dispatcher.get_settings", lambda: _settings_watch())
    monkeypatch.setattr("app.alerts.email.send_email_alert", lambda *a, **k: "sent")

    deliveries = dispatch_alerts(
        "evt2",
        AlertType.NEW_ACTIVE_OUTAGE,
        {"district": "Moka", "locality": "L", "street_normalized": "s", "display_time": "x"},
    )
    assert deliveries == []
    row = memory_db.execute(
        "SELECT COUNT(*) AS c FROM watch_notification_log WHERE user_id = 'u2'"
    ).fetchone()
    assert row["c"] == 1
