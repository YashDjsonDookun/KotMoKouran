from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from markupsafe import escape
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.alert import AlertType

logger = get_logger("alerts.email")

_SUBJECT_MAP = {
    AlertType.NEW_ACTIVE_OUTAGE: "Power Outage Alert - {district}",
    AlertType.NEW_UPCOMING_PLANNED: "Upcoming Planned Outage - {district}",
    AlertType.UPDATED_END_TIME: "Outage Update - End Time Changed",
    AlertType.SCOPE_EXPANDED: "Outage Scope Expanded - {district}",
    AlertType.OUTAGE_CLEARED: "Outage Cleared - {district}",
    AlertType.DAILY_DIGEST: "KotMoKouran Daily Digest",
}


def send_email_alert(recipient: str, alert_type: AlertType, event_data: dict) -> str:
    settings = get_settings()
    email_cfg = settings.email

    if not email_cfg.enabled:
        logger.info("email_disabled_skipping", recipient=recipient)
        return "disabled"

    subject_template = _SUBJECT_MAP.get(alert_type, "KotMoKouran Alert")
    subject = subject_template.format(**event_data)

    body = _render_template(alert_type, event_data)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = email_cfg.from_address
    msg["To"] = recipient
    msg.attach(MIMEText(body, "html"))

    try:
        with smtplib.SMTP(email_cfg.smtp_host, email_cfg.smtp_port) as server:
            if email_cfg.use_tls:
                server.starttls()
            if email_cfg.smtp_user:
                server.login(email_cfg.smtp_user, email_cfg.smtp_password.get_secret_value())
            server.send_message(msg)

        logger.info("email_sent", recipient=recipient, alert_type=alert_type.value)
        return "sent"
    except Exception as e:
        logger.error("email_failed", error=str(e))
        raise


_jinja_env: Environment | None = None


def _get_jinja_env() -> Environment:
    global _jinja_env
    if _jinja_env is None:
        settings = get_settings()
        template_dir = settings.project_root / "app" / "alerts" / "templates"
        _jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(["html"]),
        )
    return _jinja_env


def _render_template(alert_type: AlertType, event_data: dict) -> str:
    try:
        env = _get_jinja_env()
        template = env.get_template(f"{alert_type.value}.html")
        return template.render(**event_data)
    except Exception:
        return _fallback_template(alert_type, event_data)


def _fallback_template(alert_type: AlertType, data: dict) -> str:
    return f"""
    <html><body>
    <h2>KotMoKouran Alert</h2>
    <p><strong>Type:</strong> {alert_type.value.replace('_', ' ').title()}</p>
    <p><strong>District:</strong> {escape(data.get('district', 'N/A'))}</p>
    <p><strong>Locality:</strong> {escape(data.get('locality', 'N/A'))}</p>
    <p><strong>Streets:</strong> {escape(data.get('street_normalized', 'N/A'))}</p>
    <p><strong>Time:</strong> {escape(data.get('display_time', 'N/A'))}</p>
    <hr><p><small>KotMoKouran - Power outage monitoring for Mauritius</small></p>
    </body></html>
    """
