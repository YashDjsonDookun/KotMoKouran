from __future__ import annotations

from app.matching.engine import _compute_match, match_address_against_events
from app.models.address import SavedAddress


def _insert_event(conn, event_id, district, locality, street, status="active"):
    conn.execute(
        """INSERT INTO outage_events
           (event_id, source_id, district, locality, street_normalized, status)
           VALUES (?, 'ceb', ?, ?, ?, ?)""",
        (event_id, district, locality, street, status),
    )


class TestMatchAddressAgainstEvents:
    def test_exact_district_locality(self, memory_db):
        _insert_event(memory_db, "e1", "Moka", "Dagotiere", "Providence, Melrose")
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="Dagotiere, Moka",
            district="Moka",
            locality="Dagotiere",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) >= 1
        assert matches[0].match_confidence > 0

    def test_fuzzy_street_match(self, memory_db):
        _insert_event(
            memory_db,
            "e1",
            "Plaines Wilhems",
            "Rose-Hill",
            "Avenue Sivananda, Avenue Couacad",
        )
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="Ave Sivananda, Rose-Hill",
            district="Plaines Wilhems",
            locality="Rose-Hill",
            street="Ave Sivananda",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) >= 1
        assert matches[0].match_confidence >= 0.5

    def test_no_match_different_district(self, memory_db):
        _insert_event(memory_db, "e1", "Moka", "Dagotiere", "Providence")
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="Somewhere in Flacq",
            district="Flacq",
            locality="Centre de Flacq",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) == 0

    def test_ignores_cleared_events(self, memory_db):
        _insert_event(memory_db, "e1", "Moka", "Dagotiere", "Providence", status="cleared")
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="Dagotiere, Moka",
            district="Moka",
            locality="Dagotiere",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) == 0

    def test_street_name_only_matches_avenue(self, memory_db):
        """PWA search: single token like 'sivananda' finds 'Avenue Sivananda, ...'."""
        _insert_event(
            memory_db,
            "e1",
            "Plaines Wilhems",
            "Rose-Hill",
            "Avenue Sivananda, Avenue Couacad",
        )
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="sivananda",
            district="",
            locality="",
            street="",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) >= 1
        assert matches[0].event_id == "e1"

    def test_locality_rosehill_vs_hyphenated(self, memory_db):
        _insert_event(memory_db, "e1", "Plaines Wilhems", "Rose-Hill", "Some Street")
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="rosehill",
            district="Plaines Wilhems",
            locality="rosehill",
            street="",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) >= 1

    def test_accent_insensitive_locality(self, memory_db):
        _insert_event(memory_db, "e1", "Curepipe", "Floréal", "Rue des Écoles")
        addr = SavedAddress(
            address_id="a1",
            full_address_raw="floreal",
            district="Curepipe",
            locality="floreal",
            street="",
        )
        matches = match_address_against_events(memory_db, addr)
        assert len(matches) >= 1


class TestComputeMatch:
    def test_full_exact_match(self):
        addr = SavedAddress(
            address_id="a1", full_address_raw="test",
            district="Moka", locality="Dagotiere", street="Providence",
        )
        event = {"district": "Moka", "locality": "Dagotiere", "street_normalized": "Providence"}
        score, reason = _compute_match(addr, event, 70)
        assert score >= 0.9
        assert "district exact" in reason

    def test_zero_for_wrong_district(self):
        addr = SavedAddress(
            address_id="a1", full_address_raw="test",
            district="Flacq", locality="CF",
        )
        event = {"district": "Moka", "locality": "Dagotiere", "street_normalized": "X"}
        score, _ = _compute_match(addr, event, 70)
        assert score == 0.0
