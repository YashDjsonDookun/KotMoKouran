from __future__ import annotations

from unittest.mock import patch

from app.alerts.email import send_email_alert, _fallback_template
from app.models.alert import AlertType


def test_email_disabled_returns_disabled():
    with patch("app.alerts.email.get_settings") as mock:
        mock.return_value.email.enabled = False
        result = send_email_alert("test@example.com", AlertType.NEW_ACTIVE_OUTAGE, {"district": "Moka"})
        assert result == "disabled"


def test_fallback_template_renders():
    html = _fallback_template(AlertType.NEW_ACTIVE_OUTAGE, {
        "district": "Moka",
        "locality": "Dagotiere",
        "street_normalized": "Providence",
        "display_time": "2026-03-28 14:00 - 16:00",
    })
    assert "Moka" in html
    assert "Dagotiere" in html
    assert "KotMoKouran" in html
