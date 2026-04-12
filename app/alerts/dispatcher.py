from __future__ import annotations

import csv
import hashlib
import sqlite3
import uuid
from datetime import datetime, time, timezone
from pathlib import Path

from app.core.config import get_settings
from app.core.db import get_connection
from app.core.logging import get_logger
from app.models.alert import AlertType, AlertChannel, AlertDelivery

logger = get_logger("alerts.dispatcher")


def _watch_recently_sent(
    conn: sqlite3.Connection, user_id: str, event_id: str, cooldown_minutes: int
) -> bool:
    row = conn.execute(
        """SELECT sent_at FROM watch_notification_log
           WHERE user_id = ? AND event_id = ?
           ORDER BY sent_at DESC LIMIT 1""",
        (user_id, event_id),
    ).fetchone()
    if not row:
        return False
    try:
        last_sent = datetime.fromisoformat(row["sent_at"])
        elapsed = (datetime.now(timezone.utc) - last_sent).total_seconds() / 60
        return elapsed < cooldown_minutes
    except (ValueError, TypeError):
        return False


def _log_watch_notification(
    conn: sqlite3.Connection,
    user_id: str,
    event_id: str,
    alert_type: AlertType,
    when: datetime,
) -> None:
    conn.execute(
        """INSERT INTO watch_notification_log
           (log_id, user_id, event_id, alert_type, sent_at)
           VALUES (?, ?, ?, ?, ?)""",
        (
            uuid.uuid4().hex[:16],
            user_id,
            event_id,
            alert_type.value,
            when.isoformat(),
        ),
    )


def _dispatch_watch_emails(
    conn: sqlite3.Connection,
    event_id: str,
    alert_type: AlertType,
    event_data: dict,
    settings,
    skip_user_ids: set[str],
    now: datetime,
) -> int:
    if not settings.email.enabled:
        return 0
    synthetic_quiet = {
        "quiet_hours_start": settings.alerts.quiet_hours_start,
        "quiet_hours_end": settings.alerts.quiet_hours_end,
    }
    rows = conn.execute(
        """SELECT w.user_id, u.email FROM watched_events w
           JOIN users u ON u.user_id = w.user_id
           WHERE w.event_id = ?""",
        (event_id,),
    ).fetchall()
    sent = 0
    from app.alerts.email import send_email_alert

    for row in rows:
        uid = row["user_id"]
        if uid in skip_user_ids:
            continue
        if _in_quiet_hours(synthetic_quiet, now):
            logger.debug("watch_skipped_quiet_hours", user_id=uid)
            continue
        if _watch_recently_sent(conn, uid, event_id, settings.alerts.cooldown_minutes):
            logger.debug("watch_skipped_cooldown", user_id=uid)
            continue
        try:
            result = send_email_alert(row["email"], alert_type, event_data)
        except Exception as e:
            logger.error("watch_email_failed", user_id=uid, error=str(e))
            continue
        if result == "sent":
            _log_watch_notification(conn, uid, event_id, alert_type, now)
            sent += 1
    return sent


def dispatch_alerts(
    event_id: str,
    alert_type: AlertType,
    event_data: dict,
) -> list[AlertDelivery]:
    settings = get_settings()
    deliveries: list[AlertDelivery] = []
    now = datetime.now(timezone.utc)

    notified_user_ids: set[str] = set()

    with get_connection() as conn:
        subs = conn.execute(
            """SELECT s.*, a.district, a.locality, a.full_address_raw
               FROM alert_subscriptions s
               JOIN saved_addresses a ON s.address_id = a.address_id
               JOIN address_matches m ON m.address_id = s.address_id AND m.event_id = ?
               WHERE s.enabled = 1 AND m.is_currently_relevant = 1""",
            (event_id,),
        ).fetchall()

        for sub in subs:
            sub_dict = dict(sub)

            if _in_quiet_hours(sub_dict, now):
                logger.debug("skipped_quiet_hours", subscription_id=sub_dict["subscription_id"])
                continue

            if _recently_sent(conn, sub_dict["subscription_id"], event_id, settings.alerts.cooldown_minutes):
                logger.debug("skipped_cooldown", subscription_id=sub_dict["subscription_id"])
                continue

            payload_hash = hashlib.sha256(
                f"{sub_dict['subscription_id']}|{event_id}|{alert_type.value}".encode()
            ).hexdigest()[:16]

            delivery = AlertDelivery(
                alert_id=uuid.uuid4().hex[:16],
                subscription_id=sub_dict["subscription_id"],
                event_id=event_id,
                alert_type=alert_type,
                payload_hash=payload_hash,
                sent_at=now,
                delivery_status="pending",
            )

            channel = AlertChannel(sub_dict["channel"])
            try:
                result = _send(channel, sub_dict["recipient"], alert_type, event_data)
                delivery.delivery_status = "sent"
                delivery.provider_response = result
                if result != "disabled":
                    uid = sub_dict.get("user_id")
                    if uid:
                        notified_user_ids.add(uid)
            except Exception as e:
                delivery.delivery_status = "failed"
                delivery.provider_response = str(e)
                logger.error("alert_send_failed", error=str(e))

            _record_delivery(conn, delivery)
            _append_csv(delivery, settings)
            deliveries.append(delivery)

        watch_sent = _dispatch_watch_emails(
            conn,
            event_id,
            alert_type,
            event_data,
            settings,
            notified_user_ids,
            now,
        )

    logger.info(
        "dispatch_complete",
        deliveries=len(deliveries),
        watch_emails=watch_sent,
        alert_type=alert_type.value,
    )
    return deliveries


def _in_quiet_hours(sub: dict, now: datetime) -> bool:
    start_str = sub.get("quiet_hours_start")
    end_str = sub.get("quiet_hours_end")
    if not start_str or not end_str:
        return False

    try:
        start = time.fromisoformat(start_str)
        end = time.fromisoformat(end_str)
        current = now.time()
        if start <= end:
            return start <= current <= end
        return current >= start or current <= end
    except (ValueError, TypeError):
        return False


def _recently_sent(conn: sqlite3.Connection, subscription_id: str, event_id: str, cooldown_minutes: int) -> bool:
    cursor = conn.execute(
        """SELECT sent_at FROM alert_deliveries
           WHERE subscription_id = ? AND event_id = ? AND delivery_status = 'sent'
           ORDER BY sent_at DESC LIMIT 1""",
        (subscription_id, event_id),
    )
    row = cursor.fetchone()
    if not row:
        return False

    try:
        last_sent = datetime.fromisoformat(row["sent_at"])
        elapsed = (datetime.now(timezone.utc) - last_sent).total_seconds() / 60
        return elapsed < cooldown_minutes
    except (ValueError, TypeError):
        return False


def _send(channel: AlertChannel, recipient: str, alert_type: AlertType, event_data: dict) -> str:
    if channel == AlertChannel.EMAIL:
        from app.alerts.email import send_email_alert
        return send_email_alert(recipient, alert_type, event_data)
    elif channel == AlertChannel.TELEGRAM:
        from app.alerts.telegram import send_telegram_alert
        return send_telegram_alert(recipient, alert_type, event_data)
    elif channel == AlertChannel.WEBHOOK:
        from app.alerts.webhook import send_webhook_alert
        return send_webhook_alert(recipient, alert_type, event_data)
    raise ValueError(f"Unknown channel: {channel}")


def _record_delivery(conn: sqlite3.Connection, delivery: AlertDelivery) -> None:
    conn.execute(
        """INSERT INTO alert_deliveries
           (alert_id, subscription_id, event_id, alert_type, payload_hash,
            sent_at, delivery_status, provider_response)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            delivery.alert_id, delivery.subscription_id, delivery.event_id,
            delivery.alert_type.value, delivery.payload_hash,
            delivery.sent_at.isoformat() if delivery.sent_at else None,
            delivery.delivery_status, delivery.provider_response,
        ),
    )


def _append_csv(delivery: AlertDelivery, settings: "Settings") -> None:
    csv_path = settings.project_root / settings.paths.state_dir / "alerts_history.csv"
    write_header = not csv_path.exists() or csv_path.stat().st_size == 0
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["alert_id", "subscription_id", "event_id", "alert_type", "payload_hash", "sent_at", "delivery_status", "provider_response"])
        writer.writerow([
            delivery.alert_id, delivery.subscription_id, delivery.event_id,
            delivery.alert_type.value, delivery.payload_hash,
            delivery.sent_at.isoformat() if delivery.sent_at else "",
            delivery.delivery_status, delivery.provider_response,
        ])
