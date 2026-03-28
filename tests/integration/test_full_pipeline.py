from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from app.adapters.ceb.fetcher import FetchResult
from app.core.db import init_db, get_connection


FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture
def setup_pipeline(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.core.db.get_db_path", lambda: db_path)
    monkeypatch.setattr("app.engine.pipeline.get_settings", _mock_settings(tmp_path))
    monkeypatch.setattr("app.matching.runner.get_connection", lambda: _get_conn(db_path))
    init_db(db_path)
    return db_path, tmp_path


def _mock_settings(tmp_path):
    from app.core.config import Settings

    def factory():
        s = Settings()
        object.__setattr__(s, '_project_root', tmp_path)
        return s

    return factory


def _get_conn(db_path):
    from app.core.db import get_connection
    return get_connection(db_path)


@pytest.mark.integration
def test_full_pipeline_creates_events(setup_pipeline):
    from datetime import datetime, timezone

    db_path, tmp_path = setup_pipeline
    html = (FIXTURES_DIR / "ceb_sample.html").read_text()

    fake_result = FetchResult(
        html=html, url="https://ceb.mu/test", http_status=200,
        duration_ms=100, content_hash="abc", raw_file_path="",
        fetched_at=datetime.now(timezone.utc),
    )

    with patch("app.engine.pipeline.fetch_ceb_page", return_value=fake_result):
        with patch("app.matching.runner.get_connection"):
            from app.engine.pipeline import run_pipeline
            stats = run_pipeline("ceb")

    assert stats["new"] >= 4

    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM outage_events").fetchall()
        assert len(rows) >= 4
        districts = {r["district"] for r in rows}
        assert "Moka" in districts
