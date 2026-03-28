import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.db import get_db_path


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    return conn


def render():
    st.header("Saved Addresses")

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised.")
        return

    conn = _get_conn()

    total = conn.execute("SELECT COUNT(*) FROM saved_addresses").fetchone()[0]
    active_count = conn.execute("SELECT COUNT(*) FROM saved_addresses WHERE active = 1").fetchone()[0]
    match_count = conn.execute(
        "SELECT COUNT(*) FROM address_matches WHERE is_currently_relevant = 1"
    ).fetchone()[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Addresses", total)
    c2.metric("Active", active_count)
    c3.metric("Current Matches", match_count)

    st.markdown("---")

    with st.expander("Add New Address", expanded=total == 0):
        with st.form("add_address", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            with fc1:
                label = st.text_input("Label", placeholder="e.g. Home, Office")
                full_addr = st.text_input("Full address", placeholder="Royal Road, Quatre Bornes")
            with fc2:
                district = st.text_input("District", placeholder="e.g. Plaines Wilhems")
                locality = st.text_input("Locality", placeholder="e.g. Quatre Bornes")

            street = st.text_input("Street", placeholder="e.g. Royal Road")

            fc3, fc4 = st.columns(2)
            with fc3:
                matching_mode = st.selectbox("Matching mode", ["fuzzy", "strict"])
            with fc4:
                is_active = st.checkbox("Active", value=True)

            submitted = st.form_submit_button("Save Address", type="primary")
            if submitted:
                if not full_addr and not (district and locality):
                    st.error("Provide at least a full address or district + locality.")
                else:
                    now = datetime.now(timezone.utc).isoformat()
                    addr_id = uuid.uuid4().hex[:16]
                    conn.execute(
                        """INSERT INTO saved_addresses
                           (address_id, user_id, label, full_address_raw, district, locality,
                            street, matching_mode, active, created_at, updated_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            addr_id, "admin", label, full_addr, district, locality,
                            street, matching_mode, 1 if is_active else 0, now, now,
                        ),
                    )
                    conn.commit()
                    st.success(f"Address saved (ID: {addr_id})")
                    st.rerun()

    st.markdown("---")
    st.subheader("All Saved Addresses")

    show_inactive = st.checkbox("Show inactive addresses", value=False)
    query = "SELECT * FROM saved_addresses"
    if not show_inactive:
        query += " WHERE active = 1"
    query += " ORDER BY created_at DESC"

    addresses = conn.execute(query).fetchall()

    if not addresses:
        st.info("No saved addresses. Add one above.")
        conn.close()
        return

    for addr in addresses:
        a = dict(addr)
        status_icon = "✅" if a["active"] else "⏸️"
        addr_display = a["full_address_raw"] or (a["district"] + ", " + a["locality"])
        with st.expander(f"{status_icon} **{a['label'] or 'Unnamed'}** — {addr_display}"):
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**District:** {a['district'] or '—'}")
            c2.markdown(f"**Locality:** {a['locality'] or '—'}")
            c3.markdown(f"**Street:** {a['street'] or '—'}")

            c4, c5 = st.columns(2)
            c4.markdown(f"**Mode:** {a['matching_mode']}")
            c5.markdown(f"**Created:** {a['created_at'] or '—'}")

            matches = conn.execute(
                """SELECT m.*, e.district as ev_district, e.locality as ev_locality,
                          e.street_normalized, e.status, e.start_time, e.end_time_expected
                   FROM address_matches m
                   JOIN outage_events e ON m.event_id = e.event_id
                   WHERE m.address_id = ? AND m.is_currently_relevant = 1
                   ORDER BY m.match_confidence DESC""",
                (a["address_id"],),
            ).fetchall()

            if matches:
                st.markdown(f"**{len(matches)} active match(es):**")
                for m in matches:
                    md = dict(m)
                    st.markdown(
                        f"- **{md['ev_district']}/{md['ev_locality']}** — "
                        f"{md['street_normalized'] or '—'} — "
                        f"Confidence: {md['match_confidence']:.0%} — "
                        f"Status: {md['status']} — "
                        f"Reason: {md['match_reason']}"
                    )
            else:
                st.caption("No current outage matches for this address.")

            btn_col1, btn_col2, btn_col3 = st.columns(3)
            with btn_col1:
                if a["active"]:
                    if st.button("Deactivate", key=f"deact_{a['address_id']}"):
                        conn.execute(
                            "UPDATE saved_addresses SET active = 0, updated_at = ? WHERE address_id = ?",
                            (datetime.now(timezone.utc).isoformat(), a["address_id"]),
                        )
                        conn.commit()
                        st.rerun()
                else:
                    if st.button("Activate", key=f"act_{a['address_id']}"):
                        conn.execute(
                            "UPDATE saved_addresses SET active = 1, updated_at = ? WHERE address_id = ?",
                            (datetime.now(timezone.utc).isoformat(), a["address_id"]),
                        )
                        conn.commit()
                        st.rerun()
            with btn_col2:
                if st.button("Run Matching", key=f"match_{a['address_id']}"):
                    from app.matching.engine import match_address_against_events
                    from app.models.address import SavedAddress

                    sa = SavedAddress(
                        address_id=a["address_id"],
                        full_address_raw=a["full_address_raw"] or "",
                        district=a["district"] or "",
                        locality=a["locality"] or "",
                        street=a["street"] or "",
                    )
                    results = match_address_against_events(conn, sa)
                    if results:
                        st.success(f"Found {len(results)} match(es). Refresh to see them.")
                    else:
                        st.info("No matches found against current outages.")
            with btn_col3:
                if st.button("Delete", key=f"del_{a['address_id']}", type="secondary"):
                    conn.execute("DELETE FROM address_matches WHERE address_id = ?", (a["address_id"],))
                    conn.execute("DELETE FROM saved_addresses WHERE address_id = ?", (a["address_id"],))
                    conn.commit()
                    st.rerun()

            st.caption(f"ID: {a['address_id']}")

    conn.close()
