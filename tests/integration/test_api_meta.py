from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.db import get_connection, init_db


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    init_db(db_path)
    yield


client = TestClient(app)


def test_meta_returns_shape():
    resp = client.get("/meta")
    assert resp.status_code == 200
    data = resp.json()
    assert data["server_time_utc"]
    assert "app" in data
    assert data["app"]["timezone"] == "Indian/Mauritius"
    assert "scheduler" in data
    assert data["scheduler"]["fast_poll_minutes"] >= 1
    assert "outage_counts" in data
    assert "active" in data["outage_counts"]


def test_meta_with_fetch_and_job(tmp_path, monkeypatch):
    db_path = tmp_path / "m.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """INSERT INTO source_fetches
               (fetch_id, source_id, url, fetched_at, http_status, duration_ms,
                content_hash, raw_file_path, parser_used, error_text)
               VALUES ('f1', 'ceb_mu', 'https://ceb.mu/x',
                       '2026-01-15T12:00:00+00:00', 200, 100,
                       'abc', '', 'p', '')"""
        )
        conn.execute(
            """INSERT INTO job_runs
               (run_id, job_id, started_at, finished_at, status,
                records_processed, errors, notes)
               VALUES ('r1', 'fast_poll',
                       '2026-01-15T12:00:01+00:00', '2026-01-15T12:00:05+00:00',
                       'completed', 3, 0, '')"""
        )
    c = TestClient(app)
    resp = c.get("/meta")
    assert resp.status_code == 200
    body = resp.json()
    assert body["last_source_fetch"]["http_status"] == 200
    assert body["last_pipeline_run"]["status"] == "completed"
    assert body["next_data_check_estimate_utc"]
