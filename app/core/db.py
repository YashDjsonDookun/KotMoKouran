from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from app.core.config import get_settings

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS outage_events (
    event_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL DEFAULT 'ceb_mu',
    source_url TEXT DEFAULT '',
    country TEXT DEFAULT 'MU',
    territory TEXT DEFAULT 'mauritius',
    district TEXT NOT NULL,
    locality TEXT NOT NULL,
    street_text_raw TEXT DEFAULT '',
    street_normalized TEXT DEFAULT '',
    outage_type TEXT DEFAULT 'planned',
    status TEXT DEFAULT 'upcoming',
    title TEXT DEFAULT '',
    description_raw TEXT DEFAULT '',
    start_time TEXT,
    end_time_expected TEXT,
    notice_date TEXT,
    first_seen_at TEXT,
    last_seen_at TEXT,
    cleared_at TEXT,
    record_hash TEXT DEFAULT '',
    parser_version TEXT DEFAULT '1.0'
);

CREATE TABLE IF NOT EXISTS event_versions (
    version_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    seen_at TEXT NOT NULL,
    raw_hash TEXT DEFAULT '',
    normalized_hash TEXT DEFAULT '',
    changed_fields TEXT DEFAULT '',
    raw_reference_path TEXT DEFAULT '',
    FOREIGN KEY (event_id) REFERENCES outage_events(event_id)
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    preferred_districts TEXT DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS watched_events (
    watch_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(user_id, event_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (event_id) REFERENCES outage_events(event_id)
);

CREATE TABLE IF NOT EXISTS watch_notification_log (
    log_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    sent_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS saved_addresses (
    address_id TEXT PRIMARY KEY,
    user_id TEXT DEFAULT 'default',
    label TEXT DEFAULT '',
    full_address_raw TEXT NOT NULL,
    district TEXT DEFAULT '',
    locality TEXT DEFAULT '',
    street TEXT DEFAULT '',
    postal_code TEXT DEFAULT '',
    lat REAL,
    lon REAL,
    matching_mode TEXT DEFAULT 'fuzzy',
    active INTEGER DEFAULT 1,
    created_at TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS address_matches (
    match_id TEXT PRIMARY KEY,
    address_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    match_confidence REAL DEFAULT 0.0,
    match_reason TEXT DEFAULT '',
    is_currently_relevant INTEGER DEFAULT 1,
    computed_at TEXT,
    FOREIGN KEY (address_id) REFERENCES saved_addresses(address_id),
    FOREIGN KEY (event_id) REFERENCES outage_events(event_id)
);

CREATE TABLE IF NOT EXISTS alert_subscriptions (
    subscription_id TEXT PRIMARY KEY,
    user_id TEXT DEFAULT 'default',
    address_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    recipient TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    quiet_hours_start TEXT,
    quiet_hours_end TEXT,
    created_at TEXT,
    FOREIGN KEY (address_id) REFERENCES saved_addresses(address_id)
);

CREATE TABLE IF NOT EXISTS alert_deliveries (
    alert_id TEXT PRIMARY KEY,
    subscription_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    payload_hash TEXT DEFAULT '',
    sent_at TEXT,
    delivery_status TEXT DEFAULT 'pending',
    provider_response TEXT DEFAULT '',
    FOREIGN KEY (subscription_id) REFERENCES alert_subscriptions(subscription_id),
    FOREIGN KEY (event_id) REFERENCES outage_events(event_id)
);

CREATE TABLE IF NOT EXISTS job_runs (
    run_id TEXT PRIMARY KEY,
    job_id TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    status TEXT DEFAULT 'pending',
    records_processed INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS source_fetches (
    fetch_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    url TEXT NOT NULL,
    fetched_at TEXT,
    http_status INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0,
    content_hash TEXT DEFAULT '',
    raw_file_path TEXT DEFAULT '',
    parser_used TEXT DEFAULT '',
    error_text TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_saved_addresses_user ON saved_addresses(user_id);
CREATE INDEX IF NOT EXISTS idx_events_district ON outage_events(district);
CREATE INDEX IF NOT EXISTS idx_events_status ON outage_events(status);
CREATE INDEX IF NOT EXISTS idx_events_locality ON outage_events(locality);
CREATE INDEX IF NOT EXISTS idx_events_start ON outage_events(start_time);
CREATE INDEX IF NOT EXISTS idx_versions_event ON event_versions(event_id);
CREATE INDEX IF NOT EXISTS idx_matches_address ON address_matches(address_id);
CREATE INDEX IF NOT EXISTS idx_matches_event ON address_matches(event_id);
CREATE INDEX IF NOT EXISTS idx_subs_address ON alert_subscriptions(address_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_sub ON alert_deliveries(subscription_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_sub_event ON alert_deliveries(subscription_id, event_id, delivery_status);
CREATE INDEX IF NOT EXISTS idx_watches_user ON watched_events(user_id);
CREATE INDEX IF NOT EXISTS idx_watches_event ON watched_events(event_id);
CREATE INDEX IF NOT EXISTS idx_watch_log_user_event ON watch_notification_log(user_id, event_id);
"""


def get_db_path() -> Path:
    settings = get_settings()
    return settings.project_root / settings.paths.db_file


def _migrate_schema(conn: sqlite3.Connection) -> None:
    """Apply additive schema changes for existing databases."""
    user_cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "preferred_districts" not in user_cols:
        conn.execute(
            "ALTER TABLE users ADD COLUMN preferred_districts TEXT DEFAULT '[]'"
        )
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS watched_events (
            watch_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            event_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(user_id, event_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (event_id) REFERENCES outage_events(event_id)
        );
        CREATE TABLE IF NOT EXISTS watch_notification_log (
            log_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            event_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            sent_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_watches_user ON watched_events(user_id);
        CREATE INDEX IF NOT EXISTS idx_watches_event ON watched_events(event_id);
        CREATE INDEX IF NOT EXISTS idx_watch_log_user_event ON watch_notification_log(user_id, event_id);
        """
    )


def init_db(db_path: Path | str | None = None) -> None:
    path = Path(db_path) if db_path else get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        conn.executescript(_SCHEMA_SQL)
        _migrate_schema(conn)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Generator[sqlite3.Connection, None, None]:
    path = Path(db_path) if db_path else get_db_path()
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
