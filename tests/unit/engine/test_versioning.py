from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.engine.versioning import create_version
from app.models.outage import OutageEvent

MU = ZoneInfo("Indian/Mauritius")


def test_creates_version_row(memory_db):
    event = OutageEvent(
        event_id="test123",
        district="Moka",
        locality="Dagotiere",
        record_hash="abc123",
        start_time=datetime(2026, 3, 28, 14, 0, tzinfo=MU),
        end_time_expected=datetime(2026, 3, 28, 16, 0, tzinfo=MU),
    )
    changes = {"street_normalized": ("old", "new")}
    version = create_version(memory_db, event, changes)

    assert version.version_id != ""
    assert version.event_id == "test123"
    assert "street_normalized" in version.changed_fields

    row = memory_db.execute(
        "SELECT * FROM event_versions WHERE version_id = ?", (version.version_id,)
    ).fetchone()
    assert row is not None


def test_initial_version_no_changes(memory_db):
    event = OutageEvent(
        event_id="new123",
        district="Flacq",
        locality="Centre de Flacq",
    )
    version = create_version(memory_db, event, {})
    assert version.changed_fields == "initial"
