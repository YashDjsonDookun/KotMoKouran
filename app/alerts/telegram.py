from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.alert import AlertType

logger = get_logger("alerts.telegram")

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def send_telegram_alert(chat_id: str, alert_type: AlertType, event_data: dict) -> str:
    settings = get_settings()
    tg_cfg = settings.telegram

    if not tg_cfg.enabled:
        logger.info("telegram_disabled_skipping", chat_id=chat_id)
        return "disabled"

    if not tg_cfg.bot_token.get_secret_value():
        raise ValueError("Telegram bot_token not configured")

    text = _format_message(alert_type, event_data)
    url = TELEGRAM_API.format(token=tg_cfg.bot_token.get_secret_value())

    try:
        with httpx.Client(timeout=settings.webhook.timeout_seconds) as client:
            resp = client.post(url, json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
            })
            resp.raise_for_status()

        logger.info("telegram_sent", chat_id=chat_id, alert_type=alert_type.value)
        return "sent"
    except Exception as e:
        logger.error("telegram_failed", error=str(e))
        raise


def _format_message(alert_type: AlertType, data: dict) -> str:
    type_label = alert_type.value.replace("_", " ").title()
    district = data.get("district", "N/A")
    locality = data.get("locality", "N/A")
    streets = data.get("street_normalized", "N/A")
    time_str = data.get("display_time", "N/A")

    return (
        f"⚡ <b>KotMoKouran Alert</b>\n\n"
        f"<b>{type_label}</b>\n"
        f"📍 {district} - {locality}\n"
        f"🛣 {streets}\n"
        f"🕐 {time_str}"
    )
