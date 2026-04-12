from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.db import init_db, get_connection


def test_init_creates_tables(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)

    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    conn.close()

    expected = {
        "outage_events", "event_versions", "users", "saved_addresses",
        "address_matches", "alert_subscriptions", "alert_deliveries",
        "job_runs", "source_fetches", "watched_events", "watch_notification_log",
    }
    assert expected.issubset(tables)


def test_init_is_idempotent(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    init_db(db_path)

    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    conn.close()
    assert "outage_events" in tables


def test_context_manager(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)

    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO outage_events (event_id, source_id, district, locality) VALUES (?, ?, ?, ?)",
            ("test1", "ceb", "Moka", "Dag"),
        )

    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM outage_events WHERE event_id = 'test1'").fetchone()
        assert row is not None
        assert row["district"] == "Moka"
