from __future__ import annotations

# Canonical district names (aligned with CEB / Explorer UI).
MU_DISTRICTS: tuple[str, ...] = (
    "Black River",
    "Flacq",
    "Grand Port",
    "Moka",
    "Pamplemousses",
    "Plaines Wilhems",
    "Port Louis",
    "Riviere du Rempart",
    "Savanne",
    "Rodrigues",
)

MU_DISTRICT_SET = frozenset(MU_DISTRICTS)

MAX_PREFERRED_DISTRICTS = 5


def normalize_preferred_districts(values: list[str]) -> list[str]:
    """Deduplicate, keep only known districts, preserve first-seen order."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in values:
        name = (raw or "").strip()
        if name in MU_DISTRICT_SET and name not in seen:
            seen.add(name)
            out.append(name)
        if len(out) >= MAX_PREFERRED_DISTRICTS:
            break
    return out
