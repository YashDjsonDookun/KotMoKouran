from __future__ import annotations

import enum
import hashlib
from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, computed_field

# (district, locality, street, start_time_iso) — stable across event_id algorithm changes.
OutageIdentityFingerprint = tuple[str, str, str, str]


def outage_identity_fingerprint(
    district: str,
    locality: str,
    street_normalized: str,
    street_text_raw: str,
    start_time_iso: str | None,
) -> OutageIdentityFingerprint:
    """Match DB rows to the current fetch even when event_id differs."""
    d = (district or "").strip().lower()
    loc = (locality or "").strip().lower()
    street = (street_normalized or street_text_raw or "").strip().lower()
    st = (start_time_iso or "").strip()
    return (d, loc, street, st)


def outage_identity_fingerprint_from_row(row: Mapping[str, Any]) -> OutageIdentityFingerprint:
    return outage_identity_fingerprint(
        str(row.get("district") or ""),
        str(row.get("locality") or ""),
        str(row.get("street_normalized") or ""),
        str(row.get("street_text_raw") or ""),
        str(row.get("start_time") or "") or None,
    )


class OutageType(str, enum.Enum):
    PLANNED = "planned"
    UNPLANNED = "unplanned"
    UNKNOWN = "unknown"


class OutageStatus(str, enum.Enum):
    ACTIVE = "active"
    UPCOMING = "upcoming"
    CLEARED = "cleared"


class OutageEvent(BaseModel):
    event_id: str = ""
    source_id: str = "ceb_mu"
    source_url: str = ""
    country: str = "MU"
    territory: str = "mauritius"
    district: str
    locality: str
    street_text_raw: str = ""
    street_normalized: str = ""
    outage_type: OutageType = OutageType.PLANNED
    status: OutageStatus = OutageStatus.UPCOMING
    title: str = ""
    description_raw: str = ""
    start_time: Optional[datetime] = None
    end_time_expected: Optional[datetime] = None
    notice_date: Optional[datetime] = None
    first_seen_at: Optional[datetime] = None
    last_seen_at: Optional[datetime] = None
    cleared_at: Optional[datetime] = None
    record_hash: str = ""
    parser_version: str = "1.0"

    @computed_field
    @property
    def display_time(self) -> str:
        if self.start_time and self.end_time_expected:
            return (
                f"{self.start_time.strftime('%Y-%m-%d %H:%M')} - "
                f"{self.end_time_expected.strftime('%H:%M')}"
            )
        return ""

    def identity_fingerprint(self) -> OutageIdentityFingerprint:
        start_iso = self.start_time.isoformat() if self.start_time else None
        return outage_identity_fingerprint(
            self.district,
            self.locality,
            self.street_normalized,
            self.street_text_raw,
            start_iso,
        )

    def compute_record_hash(self) -> str:
        payload = (
            f"{self.source_id}|{self.district}|{self.locality}|"
            f"{self.street_normalized}|{self.start_time}|{self.end_time_expected}"
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def compute_event_key(self) -> str:
        """Logical key for deduplication."""
        time_bucket = ""
        if self.start_time:
            time_bucket = self.start_time.strftime("%Y-%m-%d-%H")
        street_part = (self.street_normalized or self.street_text_raw or "").strip()
        # Raw date line (CEB: set in normalizer) disambiguates rows that share
        # district/locality/hour/street after normalization.
        date_line = (self.description_raw or "").strip()
        payload = (
            f"{self.source_id}|{self.district}|{self.locality}|"
            f"{self.outage_type.value}|{time_bucket}|{street_part}|{date_line}"
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:32]


def build_fetch_identity_fingerprints(events: Iterable[OutageEvent]) -> frozenset[OutageIdentityFingerprint]:
    return frozenset(e.identity_fingerprint() for e in events)


class EventVersion(BaseModel):
    version_id: str = ""
    event_id: str
    seen_at: datetime
    raw_hash: str = ""
    normalized_hash: str = ""
    changed_fields: str = ""
    raw_reference_path: str = ""

    def compute_normalized_hash(self, event: OutageEvent) -> str:
        payload = (
            f"{event.district}|{event.locality}|{event.street_normalized}|"
            f"{event.start_time}|{event.end_time_expected}"
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


class OutageCandidate(BaseModel):
    """Intermediate model produced by the parser before dedup."""

    district_key: str
    district_canonical: str = ""
    locality: str
    street_text_raw: str
    date_raw: str
    start_time: Optional[datetime] = None
    end_time_expected: Optional[datetime] = None

    def to_outage_event(self, street_normalized: str = "") -> OutageEvent:
        return OutageEvent(
            district=self.district_canonical or self.district_key,
            locality=self.locality,
            street_text_raw=self.street_text_raw,
            street_normalized=street_normalized or self.street_text_raw,
            start_time=self.start_time,
            end_time_expected=self.end_time_expected,
        )
