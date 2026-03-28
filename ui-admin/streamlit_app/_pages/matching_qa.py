import sqlite3
import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))


def render():
    st.header("Address Matching QA")

    from app.core.db import get_db_path

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised. Run the pipeline first.")
        return

    st.subheader("Test an Address")
    col1, col2, col3 = st.columns(3)
    with col1:
        district = st.text_input("District", placeholder="e.g. Moka")
    with col2:
        locality = st.text_input("Locality", placeholder="e.g. Quartier Militaire")
    with col3:
        street = st.text_input("Street", placeholder="e.g. Royal Road")

    full_address = st.text_input("Or enter full address", placeholder="Royal Road, Quartier Militaire, Moka")

    if st.button("Test Match", type="primary") and (full_address or district or locality or street):
        with st.spinner("Running matching engine..."):
            try:
                from app.matching.engine import match_raw_address

                conn = sqlite3.connect(str(db_path))
                conn.row_factory = sqlite3.Row
                try:
                    matches = match_raw_address(
                        conn,
                        full_address=full_address or f"{street}, {locality}, {district}".strip(", "),
                        district=district,
                        locality=locality,
                        street=street,
                    )
                finally:
                    conn.close()

                if matches:
                    st.success(f"Found {len(matches)} match(es)")
                    for m in matches:
                        conn2 = sqlite3.connect(str(db_path))
                        conn2.row_factory = sqlite3.Row
                        event = conn2.execute(
                            "SELECT * FROM outage_events WHERE event_id = ?", (m.event_id,)
                        ).fetchone()
                        conn2.close()

                        with st.expander(
                            f"Confidence: {m.match_confidence:.0%} — {m.match_reason}",
                            expanded=True,
                        ):
                            if event:
                                ecols = st.columns(4)
                                ecols[0].metric("District", event["district"])
                                ecols[1].metric("Locality", event["locality"])
                                ecols[2].metric("Status", event["status"])
                                ecols[3].metric("Type", event["outage_type"])
                                st.text(f"Street: {event['street_normalized'] or event['street_text_raw']}")
                                st.text(f"Period: {event['start_time'] or '?'} → {event['end_time_expected'] or '?'}")
                            else:
                                st.warning(f"Event {m.event_id} not found in DB")
                else:
                    st.info("No matches found for this address against current outage events.")
            except Exception as exc:
                import traceback
                st.error(f"Matching error:\n```\n{traceback.format_exc()}\n```")

    st.markdown("---")
    st.subheader("Recent Address Matches")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    recent = conn.execute(
        "SELECT * FROM address_matches WHERE is_currently_relevant = 1 ORDER BY match_confidence DESC LIMIT 50"
    ).fetchall()
    conn.close()

    if recent:
        st.dataframe([dict(r) for r in recent], use_container_width=True)
    else:
        st.info("No active address matches. Save addresses and run the pipeline to generate matches.")
