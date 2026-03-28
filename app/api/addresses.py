from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api.outages import augment_outage_sql_dict
from app.core.db import get_connection
from app.matching.engine import match_raw_address

router = APIRouter()


class AddressCreate(BaseModel):
    label: str = ""
    full_address_raw: str
    district: str = ""
    locality: str = ""
    street: str = ""


class AddressMatchRequest(BaseModel):
    full_address_raw: str
    district: str = ""
    locality: str = ""
    street: str = ""


@router.get("")
async def list_addresses():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM saved_addresses WHERE active = 1 ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("")
async def create_address(body: AddressCreate):
    now = datetime.now(UTC).isoformat()
    addr_id = uuid.uuid4().hex[:16]

    with get_connection() as conn:
        conn.execute(
            """INSERT INTO saved_addresses
               (address_id, user_id, label, full_address_raw, district, locality,
                street, active, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (addr_id, "default", body.label, body.full_address_raw,
             body.district, body.locality, body.street, now, now),
        )

    return {
        "address_id": addr_id,
        "label": body.label,
        "full_address_raw": body.full_address_raw,
        "district": body.district,
        "locality": body.locality,
        "street": body.street,
        "active": True,
    }


@router.get("/{address_id}/status")
async def address_status(address_id: str):
    with get_connection() as conn:
        addr = conn.execute(
            "SELECT * FROM saved_addresses WHERE address_id = ?", (address_id,)
        ).fetchone()
        if not addr:
            raise HTTPException(status_code=404, detail="Address not found")

        matches = conn.execute(
            """SELECT m.*, e.district, e.locality, e.street_normalized,
                      e.status as outage_status, e.start_time, e.end_time_expected
               FROM address_matches m
               JOIN outage_events e ON m.event_id = e.event_id
               WHERE m.address_id = ? AND m.is_currently_relevant = 1
               ORDER BY m.match_confidence DESC""",
            (address_id,),
        ).fetchall()

    return {
        "address": dict(addr),
        "matches": [dict(m) for m in matches],
    }


@router.delete("/{address_id}")
async def delete_address(address_id: str):
    with get_connection() as conn:
        conn.execute(
            "UPDATE saved_addresses SET active = 0 WHERE address_id = ?",
            (address_id,),
        )
    return {"status": "deleted"}


@router.post("/match")
async def match_address(body: AddressMatchRequest):
    with get_connection() as conn:
        matches = match_raw_address(
            conn, body.full_address_raw, body.district, body.locality, body.street
        )
        event_ids = [m.event_id for m in matches]
        outages = []
        if event_ids:
            placeholders = ", ".join("?" for _ in event_ids)
            rows = conn.execute(
                f"SELECT * FROM outage_events WHERE event_id IN ({placeholders})",
                event_ids,
            ).fetchall()
            outages = [augment_outage_sql_dict(dict(r)) for r in rows]

    return {
        "matches": [m.model_dump() for m in matches],
        "outages": outages,
    }
