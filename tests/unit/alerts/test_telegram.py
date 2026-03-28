from __future__ import annotations

from unittest.mock import patch

from app.alerts.telegram import send_telegram_alert, _format_message
from app.models.alert import AlertType


def test_telegram_disabled():
    with patch("app.alerts.telegram.get_settings") as mock:
        mock.return_value.telegram.enabled = False
        result = send_telegram_alert("12345", AlertType.NEW_ACTIVE_OUTAGE, {})
        assert result == "disabled"


def test_format_message():
    text = _format_message(AlertType.NEW_ACTIVE_OUTAGE, {
        "district": "Moka",
        "locality": "Dagotiere",
        "street_normalized": "Providence",
        "display_time": "14:00 - 16:00",
    })
    assert "Moka" in text
    assert "Dagotiere" in text
    assert "KotMoKouran" in text
