from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.core.config import Settings, reset_settings
from app.core.db import init_db, get_connection


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_html() -> str:
    return (FIXTURES_DIR / "ceb_sample.html").read_text(encoding="utf-8")


@pytest.fixture
def no_outages_html() -> str:
    return (FIXTURES_DIR / "ceb_no_outages.html").read_text(encoding="utf-8")


@pytest.fixture
def malformed_html() -> str:
    return (FIXTURES_DIR / "ceb_malformed.html").read_text(encoding="utf-8")


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    from app.core.db import _SCHEMA_SQL
    conn.executescript(_SCHEMA_SQL)
    yield conn
    conn.close()


@pytest.fixture
def tmp_db(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def _reset_config():
    reset_settings()
    yield
    reset_settings()
