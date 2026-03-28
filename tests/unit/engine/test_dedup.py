from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.engine.dedup import deduplicate, detect_material_changes
from app.models.outage import OutageEvent, OutageType

MU = ZoneInfo("Indian/Mauritius")


def _make_event(**kwargs):
    defaults = {
        "district": "Moka",
        "locality": "Dagotiere",
        "street_text_raw": "Providence, Melrose",
        "street_normalized": "Providence, Melrose",
        "start_time": datetime(2026, 3, 28, 14, 0, tzinfo=MU),
        "end_time_expected": datetime(2026, 3, 28, 16, 0, tzinfo=MU),
    }
    defaults.update(kwargs)
    e = OutageEvent(**defaults)
    e.event_id = e.compute_event_key()
    e.record_hash = e.compute_record_hash()
    return e


class TestDeduplicate:
    def test_new_events(self, memory_db):
        events = [_make_event()]
        result = deduplicate(memory_db, events)
        assert len(result.new_events) == 1
        assert len(result.updated_events) == 0
        assert len(result.unchanged_events) == 0

    def test_unchanged_event(self, memory_db):
        event = _make_event()
        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality,
               street_normalized, start_time, end_time_expected, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (event.event_id, "ceb_mu", "Moka", "Dagotiere", "Providence, Melrose",
             event.start_time.isoformat(), event.end_time_expected.isoformat(), "upcoming"),
        )
        result = deduplicate(memory_db, [event])
        assert len(result.unchanged_events) == 1
        assert len(result.new_events) == 0

    def test_updated_event(self, memory_db):
        event = _make_event()
        memory_db.execute(
            """INSERT INTO outage_events (event_id, source_id, district, locality,
               street_normalized, start_time, end_time_expected, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (event.event_id, "ceb_mu", "Moka", "Dagotiere", "Old Street",
             event.start_time.isoformat(), event.end_time_expected.isoformat(), "upcoming"),
        )
        result = deduplicate(memory_db, [event])
        assert len(result.updated_events) == 1
        assert "street_normalized" in result.updated_events[0][1]


class TestDetectMaterialChanges:
    def test_no_changes(self):
        event = _make_event()
        existing = {
            "street_normalized": event.street_normalized,
            "start_time": event.start_time.isoformat(),
            "end_time_expected": event.end_time_expected.isoformat(),
            "locality": event.locality,
        }
        changes = detect_material_changes(existing, event)
        assert len(changes) == 0

    def test_street_change(self):
        event = _make_event(street_normalized="New Street")
        existing = {"street_normalized": "Old Street", "start_time": "", "end_time_expected": "", "locality": "Dagotiere"}
        changes = detect_material_changes(existing, event)
        assert "street_normalized" in changes

    def test_time_change(self):
        event = _make_event(end_time_expected=datetime(2026, 3, 28, 18, 0, tzinfo=MU))
        existing = {
            "street_normalized": event.street_normalized,
            "start_time": event.start_time.isoformat(),
            "end_time_expected": datetime(2026, 3, 28, 16, 0, tzinfo=MU).isoformat(),
            "locality": event.locality,
        }
        changes = detect_material_changes(existing, event)
        assert "end_time_expected" in changes
