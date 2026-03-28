from __future__ import annotations

import pytest
from app.adapters.ceb.normalizer import (
    normalize_district,
    normalize_locality,
    normalize_streets,
    normalize_candidates,
    reset_caches,
)
from app.adapters.ceb.parser import parse_ceb_html


@pytest.fixture(autouse=True)
def _clear_caches():
    reset_caches()
    yield
    reset_caches()


class TestNormalizeDistrict:
    def test_known_district(self):
        assert normalize_district("plainewilhems") == "Plaines Wilhems"

    def test_moka(self):
        assert normalize_district("moka") == "Moka"

    def test_blackriver(self):
        assert normalize_district("blackriver") == "Black River"

    def test_unknown_district_title_cases(self):
        result = normalize_district("newdistrict")
        assert result == "Newdistrict"


class TestNormalizeLocality:
    def test_uppercase_to_title(self):
        assert normalize_locality("ROSE-HILL") == "Rose-Hill"

    def test_strips_whitespace(self):
        assert normalize_locality("  TERRE ROUGE  ") == "Terre Rouge"

    def test_collapses_spaces(self):
        assert normalize_locality("QUATRE   BORNES") == "Quatre Bornes"

    def test_mixed_case_preserved(self):
        assert normalize_locality("Rose-Hill") == "Rose-Hill"


class TestNormalizeStreets:
    def test_expands_abbreviations(self):
        result = normalize_streets("Ave Sivananda, Ave Couacad")
        assert "Avenue" in result

    def test_strips_filler_phrases(self):
        result = normalize_streets("dans les environs de Rte St Joseph, Morc Peerun")
        assert "dans les environs de" not in result.lower()

    def test_handles_empty(self):
        assert normalize_streets("") == ""

    def test_collapses_whitespace(self):
        result = normalize_streets("  multiple   spaces   here  ")
        assert "  " not in result


class TestNormalizeCandidates:
    def test_normalizes_sample(self, sample_html):
        candidates = parse_ceb_html(sample_html)
        events = normalize_candidates(candidates)
        assert len(events) >= 4

        districts = {e.district for e in events}
        assert "Moka" in districts

        for event in events:
            assert event.event_id != ""
            assert event.record_hash != ""
