from __future__ import annotations

import sqlite3

from rapidfuzz import fuzz

from app.core.config import get_settings
from app.core.logging import get_logger
from app.matching.textnorm import compact_alnum, normalize_for_match
from app.models.address import AddressMatch, SavedAddress

logger = get_logger("matching.engine")


def _locality_fuzzy_score(addr_locality: str, event_locality: str) -> int:
    """Token set + compact form so e.g. rosehill matches Rose-Hill."""
    a, b = normalize_for_match(addr_locality), normalize_for_match(event_locality)
    if not a or not b:
        return 0
    if a == b:
        return 100
    ts = int(fuzz.token_set_ratio(a, b))
    ca, cb = compact_alnum(addr_locality), compact_alnum(event_locality)
    if not ca or not cb:
        return ts
    compact_score = int(fuzz.ratio(ca, cb))
    return max(ts, compact_score)


def _street_fuzzy_score(
    query_raw: str,
    event_street_raw: str,
    *,
    min_partial_chars: int = 4,
) -> int:
    """
    Token overlap plus partial scores so a single street token (e.g. Sivananda) matches
    'Avenue Sivananda, ...'. Short queries skip partial_ratio to avoid noisy hits.
    """
    a, b = normalize_for_match(query_raw), normalize_for_match(event_street_raw)
    if not a or not b:
        return 0
    ts = int(fuzz.token_set_ratio(a, b))
    if len(compact_alnum(query_raw)) < min_partial_chars:
        return ts
    pr = int(fuzz.partial_ratio(a, b))
    pts = int(fuzz.partial_token_sort_ratio(a, b))
    return max(ts, pr, pts)


def _free_text_event_score(query_raw: str, event: dict) -> int:
    """Ad-hoc search string against district + locality + street blob."""
    d, loc, st = (
        event.get("district") or "",
        event.get("locality") or "",
        event.get("street_normalized") or "",
    )
    blob = normalize_for_match(f"{d} {loc} {st}")
    q = normalize_for_match(query_raw)
    if not q or not blob:
        return 0
    ts = int(fuzz.token_set_ratio(q, blob))
    if len(compact_alnum(query_raw)) < 4:
        return ts
    return max(ts, int(fuzz.partial_ratio(q, blob)), int(fuzz.partial_token_sort_ratio(q, blob)))


def match_address_against_events(
    conn: sqlite3.Connection,
    address: SavedAddress,
    statuses: tuple[str, ...] = ("active", "upcoming"),
) -> list[AddressMatch]:
    settings = get_settings()
    threshold = settings.matching.fuzzy_threshold
    matches: list[AddressMatch] = []

    params: list = list(statuses)
    status_placeholders = ", ".join("?" for _ in statuses)
    query = f"SELECT * FROM outage_events WHERE status IN ({status_placeholders})"
    events = conn.execute(query, params).fetchall()

    for event in events:
        confidence, reason = _compute_match(address, dict(event), threshold)
        if confidence > 0:
            matches.append(
                AddressMatch(
                    address_id=address.address_id,
                    event_id=event["event_id"],
                    match_confidence=confidence,
                    match_reason=reason,
                    is_currently_relevant=True,
                )
            )

    matches.sort(key=lambda m: m.match_confidence, reverse=True)
    return matches


def match_raw_address(
    conn: sqlite3.Connection,
    full_address: str,
    district: str = "",
    locality: str = "",
    street: str = "",
) -> list[AddressMatch]:
    addr = SavedAddress(
        address_id="adhoc",
        full_address_raw=full_address,
        district=district,
        locality=locality,
        street=street,
    )
    return match_address_against_events(conn, addr)


def _compute_match(
    address: SavedAddress,
    event: dict,
    threshold: int,
) -> tuple[float, str]:
    reasons: list[str] = []
    score = 0.0

    addr_district = normalize_for_match(address.district)
    event_district = normalize_for_match(event.get("district") or "")

    if addr_district and event_district:
        if addr_district == event_district:
            score += 0.35
            reasons.append("district exact")
        elif compact_alnum(address.district) == compact_alnum(event.get("district") or ""):
            score += 0.35
            reasons.append("district exact (spacing)")
        else:
            return 0.0, ""
    elif addr_district and not event_district:
        return 0.0, ""

    addr_locality = normalize_for_match(address.locality)
    event_locality = normalize_for_match(event.get("locality") or "")

    if addr_locality and event_locality:
        if addr_locality == event_locality:
            score += 0.30
            reasons.append("locality exact")
        else:
            loc_pct = _locality_fuzzy_score(address.locality, event.get("locality") or "")
            if loc_pct < threshold:
                return 0.0, ""
            score += (loc_pct / 100) * 0.30
            reasons.append(f"locality fuzzy {loc_pct}%")
    elif addr_locality and not event_locality:
        return 0.0, ""

    street_field = (address.street or "").strip()
    full_raw = (address.full_address_raw or "").strip()
    addr_street_src = street_field or full_raw
    addr_street_norm = normalize_for_match(addr_street_src)
    event_street_norm = normalize_for_match(event.get("street_normalized") or "")

    if addr_street_norm and event_street_norm:
        sr = _street_fuzzy_score(addr_street_src, event.get("street_normalized") or "")
        if sr >= threshold:
            score += (sr / 100) * 0.35
            reasons.append(f"street match {sr}%")
        elif not addr_district and not addr_locality:
            fr = _free_text_event_score(full_raw, event)
            if fr >= threshold:
                score = (fr / 100) * 0.65
                reasons.append(f"free-text match {fr}%")
    elif addr_street_norm and not event_street_norm:
        if not addr_district and not addr_locality:
            fr = _free_text_event_score(full_raw, event)
            if fr >= threshold:
                score = (fr / 100) * 0.65
                reasons.append(f"free-text match {fr}%")

    if score > 0 and not reasons:
        reasons.append("partial match")

    score = min(score, 1.0)
    return round(score, 2), ", ".join(reasons)
