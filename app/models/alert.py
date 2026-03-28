from __future__ import annotations

import enum
from datetime import datetime, time
from typing import Optional

from pydantic import BaseModel


class AlertType(str, enum.Enum):
    NEW_ACTIVE_OUTAGE = "new_active_outage"
    NEW_UPCOMING_PLANNED = "new_upcoming_planned_outage"
    UPDATED_END_TIME = "updated_expected_end_time"
    SCOPE_EXPANDED = "scope_expanded"
    OUTAGE_CLEARED = "outage_cleared"
    DAILY_DIGEST = "daily_digest"


class AlertChannel(str, enum.Enum):
    EMAIL = "email"
    TELEGRAM = "telegram"
    WEBHOOK = "webhook"


class AlertSubscription(BaseModel):
    subscription_id: str = ""
    user_id: str = "default"
    address_id: str
    channel: AlertChannel
    recipient: str
    enabled: bool = True
    quiet_hours_start: Optional[time] = None
    quiet_hours_end: Optional[time] = None
    created_at: Optional[datetime] = None


class AlertDelivery(BaseModel):
    alert_id: str = ""
    subscription_id: str
    event_id: str
    alert_type: AlertType
    payload_hash: str = ""
    sent_at: Optional[datetime] = None
    delivery_status: str = "pending"
    provider_response: str = ""
