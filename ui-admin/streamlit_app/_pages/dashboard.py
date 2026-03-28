import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.db import get_db_path

_STATUS_ICONS = {"active": "🔴", "upcoming": "🟡", "cleared": "🟢"}


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    return conn


def _format_relative(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        seconds = int((now - dt).total_seconds())
        if seconds < 60:
            return "just now"
        if seconds < 3600:
            return f"{seconds // 60} min ago"
        if seconds < 86400:
            return f"{seconds // 3600}h ago"
        days = seconds // 86400
        if days == 1:
            return "yesterday"
        if days < 7:
            return f"{days}d ago"
        return dt.strftime("%b %d, %H:%M")
    except Exception:
        return iso_str


def _format_time(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%a %d %b, %H:%M")
    except Exception:
        return iso_str


def _last_fetch_time(conn: sqlite3.Connection) -> str:
    row = conn.execute(
        "SELECT fetched_at FROM source_fetches ORDER BY fetched_at DESC LIMIT 1"
    ).fetchone()
    if row:
        return _format_relative(row["fetched_at"])

    raw_dir = _PROJECT_ROOT / "data" / "raw"
    manifests = sorted(raw_dir.rglob("fetch_manifest.json"), reverse=True)
    if manifests:
        try:
            entries = json.loads(manifests[0].read_bytes())
            if entries:
                return _format_relative(entries[-1].get("fetched_at", ""))
        except Exception:
            pass
    return "—"


def _render_outage_list(conn: sqlite3.Connection, status: str) -> None:
    icon = _STATUS_ICONS.get(status, "⚪")
    events = conn.execute(
        "SELECT * FROM outage_events WHERE status = ? ORDER BY district, locality, start_time",
        (status,),
    ).fetchall()

    if not events:
        st.info(f"No {status} outages.")
        return

    current_district = None
    for ev in events:
        d = dict(ev)
        if d["district"] != current_district:
            current_district = d["district"]
            st.markdown(f"#### {current_district}")

        label = f"{icon} **{d['locality']}** — {d['street_normalized'] or d['street_text_raw'] or 'N/A'}"
        with st.expander(label, expanded=(status == "active")):
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**Type:** {d['outage_type']}")
            c2.markdown(f"**From:** {_format_time(d['start_time'])}")
            c3.markdown(f"**To:** {_format_time(d['end_time_expected'])}")

            st.markdown(f"**Streets:** {d['street_text_raw'] or '—'}")
            if d["street_normalized"] and d["street_normalized"] != d["street_text_raw"]:
                st.markdown(f"**Normalised:** {d['street_normalized']}")

            c4, c5 = st.columns(2)
            c4.markdown(f"**First seen:** {_format_relative(d['first_seen_at']) if d['first_seen_at'] else '—'}")
            c5.markdown(f"**Last seen:** {_format_relative(d['last_seen_at']) if d['last_seen_at'] else '—'}")

            if d["cleared_at"]:
                st.markdown(f"**Cleared at:** {_format_time(d['cleared_at'])}")

            st.caption(f"ID: {d['event_id']}  ·  Hash: {d['record_hash']}")


def render():
    st.header("Dashboard")

    col_title, col_refresh = st.columns([3, 1])
    with col_refresh:
        auto = st.toggle("Auto-refresh", value=False, key="dash_auto_refresh")
        if auto:
            interval = st.select_slider(
                "Interval (s)", options=[5, 10, 15, 30, 60], value=15, key="dash_interval"
            )
            import time
            time.sleep(interval)
            st.rerun()

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised yet. Run `./launch.sh dev` or `python -m app init-db`.")
        return

    conn = _get_conn()
    try:
        active = conn.execute("SELECT COUNT(*) FROM outage_events WHERE status = 'active'").fetchone()[0]
        upcoming = conn.execute("SELECT COUNT(*) FROM outage_events WHERE status = 'upcoming'").fetchone()[0]
        cleared = conn.execute("SELECT COUNT(*) FROM outage_events WHERE status = 'cleared'").fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM outage_events").fetchone()[0]
        last_fetch = _last_fetch_time(conn)

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Active", active)
        col2.metric("Upcoming", upcoming)
        col3.metric("Cleared", cleared)
        col4.metric("Total", total)
        col5.metric("Last Fetch", last_fetch)

        st.markdown("---")

        tab_active, tab_upcoming, tab_cleared, tab_stats = st.tabs([
            f"🔴 Active ({active})",
            f"🟡 Upcoming ({upcoming})",
            f"🟢 Cleared ({cleared})",
            "📊 Stats",
        ])

        with tab_active:
            _render_outage_list(conn, "active")

        with tab_upcoming:
            _render_outage_list(conn, "upcoming")

        with tab_cleared:
            _render_outage_list(conn, "cleared")

        with tab_stats:
            col_a, col_b = st.columns(2)
            with col_a:
                st.subheader("By Status")
                rows = conn.execute(
                    "SELECT status, COUNT(*) as count FROM outage_events GROUP BY status ORDER BY count DESC"
                ).fetchall()
                if rows:
                    st.dataframe([dict(r) for r in rows], use_container_width=True)

            with col_b:
                st.subheader("By District")
                rows = conn.execute(
                    "SELECT district, COUNT(*) as count FROM outage_events GROUP BY district ORDER BY count DESC"
                ).fetchall()
                if rows:
                    st.dataframe([dict(r) for r in rows], use_container_width=True)

        st.markdown("---")
        st.subheader("Recent Job Runs")
        runs = conn.execute("SELECT * FROM job_runs ORDER BY started_at DESC LIMIT 10").fetchall()
        if runs:
            st.dataframe([dict(r) for r in runs], use_container_width=True)
        else:
            st.info("No job runs recorded yet.")

        st.markdown("---")
        st.subheader("Recent Fetches")
        fetches = conn.execute(
            "SELECT fetch_id, source_id, http_status, duration_ms, content_hash, fetched_at, error_text "
            "FROM source_fetches ORDER BY fetched_at DESC LIMIT 10"
        ).fetchall()
        if fetches:
            st.dataframe([dict(r) for r in fetches], use_container_width=True)
        else:
            st.info("No fetch records yet.")

    finally:
        conn.close()
