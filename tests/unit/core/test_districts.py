from __future__ import annotations

from app.core.districts import MAX_PREFERRED_DISTRICTS, MU_DISTRICTS, normalize_preferred_districts


def test_normalize_drops_unknown_and_dedupes():
    out = normalize_preferred_districts(["Moka", "Narnia", "Moka", "Flacq"])
    assert out == ["Moka", "Flacq"]


def test_normalize_respects_max():
    out = normalize_preferred_districts([*MU_DISTRICTS, "Extra"])
    assert len(out) == MAX_PREFERRED_DISTRICTS
