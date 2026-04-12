from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_current_user_id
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
async def list_addresses(user_id: str = Depends(get_current_user_id)):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT * FROM saved_addresses
               WHERE active = 1 AND user_id = ?
               ORDER BY created_at DESC""",
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("")
async def create_address(
    body: AddressCreate,
    user_id: str = Depends(get_current_user_id),
):
    now = datetime.now(UTC).isoformat()
    addr_id = uuid.uuid4().hex[:16]

    with get_connection() as conn:
        conn.execute(
            """INSERT INTO saved_addresses
               (address_id, user_id, label, full_address_raw, district, locality,
                street, active, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (addr_id, user_id, body.label, body.full_address_raw,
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


@router.get("/{address_id}/history")
async def address_history(address_id: str, user_id: str = Depends(get_current_user_id)):
    """Timeline of outages that have matched this saved address (deduped by event)."""
    with get_connection() as conn:
        addr = conn.execute(
            """SELECT * FROM saved_addresses
               WHERE address_id = ? AND user_id = ? AND active = 1""",
            (address_id, user_id),
        ).fetchone()
        if not addr:
            raise HTTPException(status_code=404, detail="Address not found")

        rows = conn.execute(
            """
            SELECT
              m.event_id,
              MAX(m.computed_at) AS last_matched_at,
              MAX(m.is_currently_relevant) AS is_currently_relevant,
              MAX(e.district) AS district,
              MAX(e.locality) AS locality,
              MAX(e.status) AS status,
              MAX(e.outage_type) AS outage_type,
              MAX(e.start_time) AS start_time,
              MAX(e.end_time_expected) AS end_time_expected,
              MAX(e.cleared_at) AS cleared_at
            FROM address_matches m
            JOIN outage_events e ON e.event_id = m.event_id
            WHERE m.address_id = ?
            GROUP BY m.event_id
            ORDER BY last_matched_at DESC
            LIMIT 100
            """,
            (address_id,),
        ).fetchall()

    entries = []
    for r in rows:
        entries.append(
            {
                "event_id": r["event_id"],
                "last_matched_at": r["last_matched_at"],
                "is_currently_relevant": bool(r["is_currently_relevant"]),
                "district": r["district"] or "",
                "locality": r["locality"] or "",
                "status": r["status"] or "",
                "outage_type": r["outage_type"] or "",
                "start_time": r["start_time"],
                "end_time_expected": r["end_time_expected"],
                "cleared_at": r["cleared_at"],
            }
        )

    return {"address": dict(addr), "entries": entries}


@router.get("/{address_id}/status")
async def address_status(address_id: str, user_id: str = Depends(get_current_user_id)):
    with get_connection() as conn:
        addr = conn.execute(
            """SELECT * FROM saved_addresses
               WHERE address_id = ? AND user_id = ?""",
            (address_id, user_id),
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
async def delete_address(address_id: str, user_id: str = Depends(get_current_user_id)):
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE saved_addresses SET active = 0
               WHERE address_id = ? AND user_id = ?""",
            (address_id, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Address not found")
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
