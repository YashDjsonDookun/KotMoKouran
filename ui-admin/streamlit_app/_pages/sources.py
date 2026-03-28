import csv
import sys
import traceback
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))


def render():
    st.header("Sources")

    sources_path = _PROJECT_ROOT / "configs" / "sources.csv"
    if sources_path.exists():
        with open(sources_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("No sources configured.")
    else:
        st.warning("sources.csv not found.")

    st.markdown("---")
    st.subheader("Manual Fetch")

    col1, col2 = st.columns([1, 3])
    with col1:
        run_fetch = st.button("Trigger Manual Fetch", type="primary")
    with col2:
        run_pipeline = st.button("Run Full Pipeline (Fetch + Parse + Normalise)")

    if run_fetch:
        with st.spinner("Fetching CEB outage page..."):
            try:
                from app.adapters.ceb.fetcher import fetch_ceb_page

                result = fetch_ceb_page()
                if result.ok:
                    st.success(
                        f"Fetch successful — HTTP {result.http_status}, "
                        f"{result.duration_ms}ms, hash `{result.content_hash}`, "
                        f"saved to `{result.raw_file_path}`"
                    )
                else:
                    st.error(f"Fetch failed: {result.error}")
            except Exception:
                st.error(f"Exception during fetch:\n```\n{traceback.format_exc()}\n```")

    if run_pipeline:
        with st.spinner("Running full pipeline..."):
            try:
                from app.engine.pipeline import run_pipeline as _run_pipeline

                stats = _run_pipeline(source="ceb")
                st.success(
                    f"Pipeline complete — "
                    f"New: {stats['new']}, Updated: {stats['updated']}, "
                    f"Unchanged: {stats['unchanged']}, Cleared: {stats['cleared']}, "
                    f"Errors: {stats['errors']}"
                )
            except Exception:
                st.error(f"Exception during pipeline:\n```\n{traceback.format_exc()}\n```")

    st.markdown("---")
    st.subheader("Recent Fetches")

    from app.core.db import get_db_path
    import sqlite3

    db_path = get_db_path()
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        fetches = conn.execute(
            "SELECT * FROM source_fetches ORDER BY fetched_at DESC LIMIT 20"
        ).fetchall()
        conn.close()
        if fetches:
            st.dataframe([dict(r) for r in fetches], use_container_width=True)
        else:
            st.info("No fetch records in database yet.")
    else:
        st.info("Database not initialised.")
