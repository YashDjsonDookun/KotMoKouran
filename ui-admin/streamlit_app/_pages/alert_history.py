import sqlite3
import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.db import get_db_path


def render():
    st.header("Alert History")

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised.")
        return

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    total = conn.execute("SELECT COUNT(*) FROM alert_deliveries").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM alert_deliveries WHERE delivery_status = 'pending'").fetchone()[0]
    sent = conn.execute("SELECT COUNT(*) FROM alert_deliveries WHERE delivery_status = 'sent'").fetchone()[0]
    failed = conn.execute("SELECT COUNT(*) FROM alert_deliveries WHERE delivery_status = 'failed'").fetchone()[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Alerts", total)
    col2.metric("Pending", pending)
    col3.metric("Sent", sent)
    col4.metric("Failed", failed)

    st.markdown("---")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        status_filter = st.selectbox("Status", ["all", "sent", "pending", "failed"])
    with col_f2:
        type_filter = st.selectbox("Alert Type", ["all", "new_outage", "status_change", "cleared", "daily_digest"])
    with col_f3:
        limit = st.number_input("Show last N", min_value=10, max_value=500, value=50, step=10)

    query = """
        SELECT d.alert_id, d.subscription_id, d.event_id, d.alert_type,
               d.sent_at, d.delivery_status, d.provider_response,
               s.channel, s.recipient
        FROM alert_deliveries d
        LEFT JOIN alert_subscriptions s ON d.subscription_id = s.subscription_id
        WHERE 1=1
    """
    params: list = []
    if status_filter != "all":
        query += " AND d.delivery_status = ?"
        params.append(status_filter)
    if type_filter != "all":
        query += " AND d.alert_type = ?"
        params.append(type_filter)
    query += " ORDER BY d.sent_at DESC LIMIT ?"
    params.append(limit)

    deliveries = conn.execute(query, params).fetchall()

    if deliveries:
        st.dataframe([dict(r) for r in deliveries], use_container_width=True)

        for d in deliveries[:5]:
            if d["provider_response"]:
                with st.expander(f"Alert {d['alert_id']} — {d['delivery_status']}"):
                    st.text(f"Channel: {d['channel'] or 'N/A'}")
                    st.text(f"Recipient: {d['recipient'] or 'N/A'}")
                    st.text(f"Response: {d['provider_response']}")
    else:
        st.info("No alert deliveries match the current filter.")

    st.markdown("---")
    st.subheader("Active Subscriptions")

    subs = conn.execute(
        "SELECT * FROM alert_subscriptions WHERE enabled = 1 ORDER BY created_at DESC"
    ).fetchall()

    if subs:
        st.dataframe([dict(r) for r in subs], use_container_width=True)
    else:
        st.info("No active alert subscriptions. Users can subscribe via the PWA or API.")

    conn.close()
