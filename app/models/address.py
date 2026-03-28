from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SavedAddress(BaseModel):
    address_id: str = ""
    user_id: str = "default"
    label: str = ""
    full_address_raw: str
    district: str = ""
    locality: str = ""
    street: str = ""
    postal_code: str = ""
    lat: Optional[float] = None
    lon: Optional[float] = None
    matching_mode: str = "fuzzy"
    active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AddressMatch(BaseModel):
    match_id: str = ""
    address_id: str
    event_id: str
    match_confidence: float = Field(ge=0.0, le=1.0)
    match_reason: str = ""
    is_currently_relevant: bool = True
    computed_at: Optional[datetime] = None
