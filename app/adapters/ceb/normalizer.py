from __future__ import annotations

import csv
import re
from typing import Optional

from app.adapters.ceb.fetcher import CEB_URL
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.outage import OutageCandidate, OutageEvent

logger = get_logger("ceb.normalizer")

_district_map: Optional[dict[str, str]] = None
_matching_rules: Optional[list[dict[str, str]]] = None
_compiled_rules: list[tuple[str, re.Pattern, str]] | None = None


def _load_district_map() -> dict[str, str]:
    global _district_map
    if _district_map is not None:
        return _district_map

    settings = get_settings()
    path = settings.project_root / "configs" / "district_aliases.csv"
    _district_map = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("active", "true").lower() == "true":
                    _district_map[row["ceb_key"]] = row["canonical_value"]
    return _district_map


def _load_matching_rules() -> list[dict[str, str]]:
    global _matching_rules
    if _matching_rules is not None:
        return _matching_rules

    settings = get_settings()
    path = settings.project_root / "configs" / "matching_rules.csv"
    _matching_rules = []
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("active", "true").lower() == "true":
                    _matching_rules.append(row)
    return _matching_rules


def normalize_district(ceb_key: str) -> str:
    district_map = _load_district_map()
    return district_map.get(ceb_key, ceb_key.replace("_", " ").title())


def normalize_locality(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"\s+", " ", text)
    return text.title() if text.isupper() else text


def _get_compiled_rules() -> list[tuple[str, re.Pattern, str]]:
    global _compiled_rules
    if _compiled_rules is not None:
        return _compiled_rules
    rules = _load_matching_rules()
    _compiled_rules = []
    for rule in rules:
        if rule["rule_type"] == "strip":
            pat = re.compile(re.escape(rule["pattern"]), re.IGNORECASE)
        elif rule["rule_type"] == "abbreviation":
            pat = re.compile(r"\b" + re.escape(rule["pattern"]) + r"\b")
        else:
            continue
        _compiled_rules.append((rule["rule_type"], pat, rule["replacement"]))
    return _compiled_rules


def normalize_streets(raw: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    text = re.sub(r"\s+", " ", text)
    for rule_type, pattern, replacement in _get_compiled_rules():
        text = pattern.sub(replacement, text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_candidates(candidates: list[OutageCandidate]) -> list[OutageEvent]:
    """Normalize a list of parsed candidates into OutageEvent objects."""
    events: list[OutageEvent] = []

    for c in candidates:
        district = normalize_district(c.district_key)
        locality = normalize_locality(c.locality)
        street_norm = normalize_streets(c.street_text_raw)

        event = c.to_outage_event(street_normalized=street_norm)
        event.district = district
        event.locality = locality
        event.source_url = CEB_URL
        event.description_raw = c.date_raw or ""
        event.record_hash = event.compute_record_hash()
        event.event_id = event.compute_event_key()

        events.append(event)

    logger.info("normalization_complete", event_count=len(events))
    return events


def reset_caches() -> None:
    global _district_map, _matching_rules, _compiled_rules
    _district_map = None
    _matching_rules = None
    _compiled_rules = None
