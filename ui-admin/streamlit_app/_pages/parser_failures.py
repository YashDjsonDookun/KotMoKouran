import json
import sqlite3
import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))


def render():
    st.header("Parser Failures")

    logs_dir = _PROJECT_ROOT / "logs"
    raw_dir = _PROJECT_ROOT / "data" / "raw"

    from app.core.db import get_db_path

    db_path = get_db_path()
    failures: list[dict] = []

    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        failed_fetches = conn.execute(
            "SELECT * FROM source_fetches WHERE error_text != '' ORDER BY fetched_at DESC LIMIT 50"
        ).fetchall()
        conn.close()
        for row in failed_fetches:
            failures.append({
                "source": row["source_id"],
                "url": row["url"],
                "time": row["fetched_at"],
                "http_status": row["http_status"],
                "error": row["error_text"],
                "type": "fetch_error",
            })

    log_file = logs_dir / "kotmokouran.log"
    if log_file.exists():
        try:
            lines = log_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            for line in reversed(lines[-500:]):
                try:
                    entry = json.loads(line)
                    if entry.get("level") == "error" and "pars" in entry.get("event", "").lower():
                        failures.append({
                            "source": entry.get("logger", ""),
                            "url": "",
                            "time": entry.get("timestamp", ""),
                            "http_status": 0,
                            "error": entry.get("event", "") + " " + entry.get("error", ""),
                            "type": "parse_error",
                        })
                except (json.JSONDecodeError, KeyError):
                    continue
        except Exception:
            pass

    if failures:
        st.warning(f"{len(failures)} failure(s) found")
        st.dataframe(failures, use_container_width=True)

        for i, f in enumerate(failures[:10]):
            with st.expander(f"{f['type']} — {f['time']}"):
                st.json(f)
    else:
        st.success("No parser or fetch failures detected.")
