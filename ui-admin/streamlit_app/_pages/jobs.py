import sqlite3
import sys
import traceback
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.db import get_db_path


def render():
    st.header("Job Runs")

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised.")
        return

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        status_filter = st.selectbox("Status", ["all", "completed", "failed", "pending"])
    with col2:
        limit = st.number_input("Show last N runs", min_value=5, max_value=500, value=50, step=10)
    with col3:
        st.write("")
        st.write("")
        if st.button("Re-run Pipeline Now", type="primary"):
            with st.spinner("Running full pipeline..."):
                try:
                    from app.engine.pipeline import run_pipeline
                    stats = run_pipeline(source="ceb")
                    st.success(
                        f"Pipeline complete — New: {stats['new']}, Updated: {stats['updated']}, "
                        f"Unchanged: {stats['unchanged']}, Cleared: {stats['cleared']}, "
                        f"Errors: {stats['errors']}"
                    )
                    st.rerun()
                except Exception:
                    st.error(f"Pipeline error:\n```\n{traceback.format_exc()}\n```")

    query = "SELECT * FROM job_runs"
    params: list = []
    if status_filter != "all":
        query += " WHERE status = ?"
        params.append(status_filter)
    query += " ORDER BY started_at DESC LIMIT ?"
    params.append(limit)

    runs = conn.execute(query, params).fetchall()

    if runs:
        summary = {}
        for r in runs:
            s = r["status"] or "unknown"
            summary[s] = summary.get(s, 0) + 1

        cols = st.columns(len(summary))
        for i, (s, c) in enumerate(summary.items()):
            cols[i].metric(s.title(), c)

        st.markdown("---")
        st.dataframe([dict(r) for r in runs], use_container_width=True)

        for r in runs[:5]:
            if r["notes"]:
                with st.expander(f"Run {r['run_id']} — {r['status']}"):
                    st.text(r["notes"])
    else:
        st.info("No job runs match the current filter.")

    conn.close()
