from __future__ import annotations

import pytest
from app.adapters.ceb.parser import (
    extract_district_data,
    parse_district_table,
    parse_french_date,
    parse_ceb_html,
)


class TestExtractDistrictData:
    def test_extracts_all_districts(self, sample_html):
        data = extract_district_data(sample_html)
        assert len(data) == 10
        expected_keys = {
            "blackriver", "flacq", "grandport", "moka", "pamplemousses",
            "plainewilhems", "portlouis", "rivieredurempart", "savanne", "rodrigues",
        }
        assert set(data.keys()) == expected_keys

    def test_returns_empty_for_malformed(self, malformed_html):
        data = extract_district_data(malformed_html)
        assert data == {}

    def test_returns_empty_for_empty_string(self):
        data = extract_district_data("")
        assert data == {}

    def test_districts_contain_html_tables(self, sample_html):
        data = extract_district_data(sample_html)
        for key, fragment in data.items():
            assert "<table" in fragment or "<h3>" in fragment


class TestParseDistrictTable:
    def test_parses_moka_district(self, sample_html):
        data = extract_district_data(sample_html)
        candidates = parse_district_table("moka", data["moka"])
        assert len(candidates) == 1
        assert candidates[0].locality == "DAGOTIERE"
        assert "PROVIDENCE" in candidates[0].street_text_raw

    def test_parses_plaine_wilhems(self, sample_html):
        data = extract_district_data(sample_html)
        candidates = parse_district_table("plainewilhems", data["plainewilhems"])
        assert len(candidates) == 2
        localities = {c.locality for c in candidates}
        assert "ROSE-HILL" in localities
        assert "CITE CHEBEL" in localities

    def test_parses_empty_district(self, sample_html):
        data = extract_district_data(sample_html)
        candidates = parse_district_table("blackriver", data["blackriver"])
        assert len(candidates) == 0

    def test_parses_rodrigues(self, sample_html):
        data = extract_district_data(sample_html)
        candidates = parse_district_table("rodrigues", data["rodrigues"])
        assert len(candidates) == 1
        assert "POINTE LAGUEL" in candidates[0].street_text_raw


class TestParseFrenchDate:
    @pytest.mark.parametrize("text,expected_day,expected_month", [
        ("Le samedi 28 mars 2026 de  14:00:00 à  16:00:00", 28, 3),
        ("Le dimanche 29 mars 2026 de  08:30:00 à  15:00:00", 29, 3),
        ("Le lundi 1 janvier 2026 de  06:00:00 à  18:00:00", 1, 1),
        ("Le mardi 15 février 2026 de  09:00:00 à  12:00:00", 15, 2),
        ("Le mercredi 10 juin 2026 de  10:00:00 à  14:00:00", 10, 6),
        ("Le jeudi 20 août 2026 de  07:00:00 à  17:00:00", 20, 8),
        ("Le vendredi 5 décembre 2026 de  08:00:00 à  16:00:00", 5, 12),
    ])
    def test_parses_all_months(self, text, expected_day, expected_month):
        start, end = parse_french_date(text)
        assert start is not None
        assert end is not None
        assert start.day == expected_day
        assert start.month == expected_month
        assert start.year == 2026

    def test_returns_none_for_empty(self):
        start, end = parse_french_date("")
        assert start is None
        assert end is None

    def test_returns_none_for_garbage(self):
        start, end = parse_french_date("not a date at all")
        assert start is None
        assert end is None

    def test_start_before_end(self):
        start, end = parse_french_date("Le samedi 28 mars 2026 de  08:00:00 à  16:00:00")
        assert start < end

    def test_timezone_is_mauritius(self):
        start, end = parse_french_date("Le samedi 28 mars 2026 de  08:00:00 à  16:00:00")
        assert str(start.tzinfo) == "Indian/Mauritius"


class TestParseCebHtml:
    def test_full_parse(self, sample_html):
        candidates = parse_ceb_html(sample_html)
        assert len(candidates) >= 4  # moka(1) + pamplemousses(1) + plaine(2) + rodrigues(1)

    def test_no_outages(self, no_outages_html):
        candidates = parse_ceb_html(no_outages_html)
        assert len(candidates) == 0

    def test_malformed_returns_empty(self, malformed_html):
        candidates = parse_ceb_html(malformed_html)
        assert len(candidates) == 0
