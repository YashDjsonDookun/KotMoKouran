from __future__ import annotations

import csv
from pathlib import Path

import pytest


ACCENTED_ROWS = [
    {"district": "Rivière du Rempart", "locality": "Grand Baie", "street": "Résidence Côtière"},
    {"district": "Plaines Wilhems", "locality": "Beau-Bassin", "street": "Rue de l'Église"},
]


class TestCSVEncoding:
    def test_utf8_roundtrip(self, tmp_path):
        csv_path = tmp_path / "test.csv"
        fieldnames = ["district", "locality", "street"]

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(ACCENTED_ROWS)

        with open(csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 2
        assert rows[0]["district"] == "Rivière du Rempart"
        assert rows[1]["street"] == "Rue de l'Église"

    def test_utf8_bom_roundtrip(self, tmp_path):
        """Windows Notepad may add a BOM. Ensure we handle it."""
        csv_path = tmp_path / "test_bom.csv"
        fieldnames = ["district", "locality", "street"]

        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(ACCENTED_ROWS)

        with open(csv_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 2
        assert rows[0]["district"] == "Rivière du Rempart"

    def test_utf8_bom_readable_without_sig(self, tmp_path):
        """Files written with BOM should still be readable with plain utf-8."""
        csv_path = tmp_path / "test_bom2.csv"
        fieldnames = ["district", "locality"]

        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerow({"district": "Moka", "locality": "Dagotière"})

        content = csv_path.read_text(encoding="utf-8")
        assert "Moka" in content
