from __future__ import annotations

from unittest.mock import patch

from app.alerts.webhook import send_webhook_alert
from app.models.alert import AlertType


def test_webhook_disabled():
    with patch("app.alerts.webhook.get_settings") as mock:
        mock.return_value.webhook.enabled = False
        result = send_webhook_alert("https://example.com/hook", AlertType.NEW_ACTIVE_OUTAGE, {})
        assert result == "disabled"
