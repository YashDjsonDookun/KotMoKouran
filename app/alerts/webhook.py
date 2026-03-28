from __future__ import annotations

from urllib.parse import urlparse

import httpx
import orjson

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.alert import AlertType

logger = get_logger("alerts.webhook")


def send_webhook_alert(url: str, alert_type: AlertType, event_data: dict) -> str:
    settings = get_settings()
    wh_cfg = settings.webhook

    if not wh_cfg.enabled:
        logger.info("webhook_disabled_skipping", url=url)
        return "disabled"

    target_url = url or wh_cfg.default_url
    if not target_url:
        raise ValueError("No webhook URL configured")

    parsed = urlparse(target_url)
    if parsed.hostname in ("localhost", "127.0.0.1", "0.0.0.0") or (parsed.hostname and parsed.hostname.startswith("169.254.")) or (parsed.hostname and parsed.hostname.startswith("10.")) or (parsed.hostname and parsed.hostname.startswith("192.168.")):
        raise ValueError(f"Webhook URL targets a private/local address: {parsed.hostname}")

    payload = {
        "source": "kotmokouran",
        "alert_type": alert_type.value,
        "event": event_data,
    }

    try:
        with httpx.Client(timeout=wh_cfg.timeout_seconds) as client:
            resp = client.post(
                target_url,
                content=orjson.dumps(payload),
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()

        logger.info("webhook_sent", url=target_url, status=resp.status_code)
        return f"sent:{resp.status_code}"
    except Exception as e:
        logger.error("webhook_failed", error=str(e))
        raise
