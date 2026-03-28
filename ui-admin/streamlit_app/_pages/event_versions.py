import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.db import get_db_path


def _format_time(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    try:
        return datetime.fromisoformat(iso_str).strftime("%a %d %b, %H:%M:%S")
    except Exception:
        return iso_str


def render():
    st.header("Event Version History")

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised.")
        return

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    total_versions = conn.execute("SELECT COUNT(*) FROM event_versions").fetchone()[0]
    total_events = conn.execute(
        "SELECT COUNT(DISTINCT event_id) FROM event_versions"
    ).fetchone()[0]
    multi_version = conn.execute(
        "SELECT COUNT(*) FROM (SELECT event_id FROM event_versions GROUP BY event_id HAVING COUNT(*) > 1)"
    ).fetchone()[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Versions", total_versions)
    c2.metric("Events Tracked", total_events)
    c3.metric("Events with Changes", multi_version)

    st.markdown("---")

    search_mode = st.radio("Browse by", ["Recent versions", "Search by event"], horizontal=True)

    if search_mode == "Search by event":
        events = conn.execute(
            """SELECT e.event_id, e.district, e.locality, e.status, COUNT(v.version_id) as version_count
               FROM outage_events e
               LEFT JOIN event_versions v ON e.event_id = v.event_id
               GROUP BY e.event_id
               ORDER BY version_count DESC, e.last_seen_at DESC"""
        ).fetchall()

        if not events:
            st.info("No events in database.")
            conn.close()
            return

        options = {
            f"{ev['district']} / {ev['locality']} ({ev['status']}) — {ev['version_count']} version(s)  [{ev['event_id'][:8]}]": ev["event_id"]
            for ev in events
        }
        selected_label = st.selectbox("Select event", list(options.keys()))
        selected_id = options[selected_label]

        _render_event_versions(conn, selected_id)

    else:
        recent = conn.execute(
            """SELECT v.*, e.district, e.locality, e.status
               FROM event_versions v
               JOIN outage_events e ON v.event_id = e.event_id
               ORDER BY v.seen_at DESC
               LIMIT 50"""
        ).fetchall()

        if not recent:
            st.info("No version records yet. Run the pipeline to start tracking changes.")
            conn.close()
            return

        for v in recent:
            d = dict(v)
            changed = d["changed_fields"] or "initial"
            icon = "🆕" if changed == "initial" else "✏️"

            with st.expander(
                f"{icon} {d['district']} / {d['locality']} — {_format_time(d['seen_at'])} — {changed}",
            ):
                c1, c2 = st.columns(2)
                c1.markdown(f"**Event ID:** `{d['event_id']}`")
                c2.markdown(f"**Version ID:** `{d['version_id']}`")

                c3, c4 = st.columns(2)
                c3.markdown(f"**Status:** {d['status']}")
                c4.markdown(f"**Seen at:** {_format_time(d['seen_at'])}")

                if d["changed_fields"] and d["changed_fields"] != "initial":
                    st.markdown(f"**Changed fields:** `{d['changed_fields']}`")

                c5, c6 = st.columns(2)
                c5.markdown(f"**Raw hash:** `{d['raw_hash'] or '—'}`")
                c6.markdown(f"**Normalised hash:** `{d['normalized_hash'] or '—'}`")

                if d["raw_reference_path"]:
                    st.caption(f"Raw file: {d['raw_reference_path']}")

    conn.close()


def _render_event_versions(conn: sqlite3.Connection, event_id: str) -> None:
    event = conn.execute("SELECT * FROM outage_events WHERE event_id = ?", (event_id,)).fetchone()
    if not event:
        st.error("Event not found.")
        return

    ev = dict(event)
    st.markdown(f"### {ev['district']} / {ev['locality']}")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Status", ev["status"])
    c2.metric("Type", ev["outage_type"])
    c3.markdown(f"**From:** {_format_time(ev['start_time'])}")
    c4.markdown(f"**To:** {_format_time(ev['end_time_expected'])}")

    st.markdown(f"**Streets:** {ev['street_text_raw'] or '—'}")
    if ev["street_normalized"] and ev["street_normalized"] != ev["street_text_raw"]:
        st.markdown(f"**Normalised:** {ev['street_normalized']}")

    st.markdown("---")
    st.subheader("Version Timeline")

    versions = conn.execute(
        "SELECT * FROM event_versions WHERE event_id = ? ORDER BY seen_at ASC",
        (event_id,),
    ).fetchall()

    if not versions:
        st.info("No versions recorded for this event.")
        return

    for i, v in enumerate(versions):
        d = dict(v)
        is_first = i == 0
        changed = d["changed_fields"] or ""
        icon = "🆕" if is_first else "✏️"
        label = "Initial version" if is_first else f"Changed: {changed}"

        with st.expander(f"{icon} v{i + 1} — {_format_time(d['seen_at'])} — {label}", expanded=is_first):
            c1, c2 = st.columns(2)
            c1.markdown(f"**Version ID:** `{d['version_id']}`")
            c2.markdown(f"**Seen at:** {_format_time(d['seen_at'])}")

            c3, c4 = st.columns(2)
            c3.markdown(f"**Raw hash:** `{d['raw_hash'] or '—'}`")
            c4.markdown(f"**Normalised hash:** `{d['normalized_hash'] or '—'}`")

            if changed and not is_first:
                st.markdown(f"**Changed fields:** `{changed}`")

            if d["raw_reference_path"]:
                st.caption(f"Raw file: {d['raw_reference_path']}")

            if i > 0:
                prev = dict(versions[i - 1])
                if d["raw_hash"] != prev["raw_hash"]:
                    st.info(f"Raw hash changed: `{prev['raw_hash']}` → `{d['raw_hash']}`")
                if d["normalized_hash"] != prev["normalized_hash"]:
                    st.info(f"Normalised hash changed: `{prev['normalized_hash']}` → `{d['normalized_hash']}`")
