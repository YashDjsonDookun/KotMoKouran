import json
import sys
from collections import deque
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

_LOGS_DIR = _PROJECT_ROOT / "logs"
_LEVEL_ICONS = {
    "error": "🔴",
    "warning": "🟡",
    "info": "🔵",
    "debug": "⚪",
}


def _tail_lines(filepath: Path, n: int) -> list[str]:
    try:
        with open(filepath, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            buf = min(size, n * 512)
            f.seek(max(0, size - buf))
            data = f.read().decode("utf-8", errors="replace")
            lines = data.splitlines()
            return lines[-n:]
    except Exception:
        return []


def _parse_log_line(line: str) -> dict | None:
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return None


def render():
    st.header("Log Viewer")

    col_h, col_r = st.columns([3, 1])
    with col_r:
        auto = st.toggle("Live tail", value=False, key="log_auto_refresh")
        if auto:
            interval = st.select_slider(
                "Refresh (s)", options=[2, 5, 10, 30], value=5, key="log_interval"
            )
            import time
            time.sleep(interval)
            st.rerun()

    log_files = sorted(_LOGS_DIR.glob("*.log"), reverse=True) if _LOGS_DIR.exists() else []

    if not log_files:
        st.info("No log files found in `logs/`. Run the pipeline or start services to generate logs.")
        return

    selected_file = st.selectbox(
        "Log file",
        [f.name for f in log_files],
        key="log_file_select",
    )
    log_path = _LOGS_DIR / selected_file

    st.caption(f"Size: {log_path.stat().st_size / 1024:.1f} KB")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        n_lines = st.number_input("Lines to show", min_value=20, max_value=2000, value=100, step=50)
    with col_f2:
        level_filter = st.selectbox("Level", ["all", "error", "warning", "info", "debug"])
    with col_f3:
        text_search = st.text_input("Search", placeholder="filter text...")

    raw_lines = _tail_lines(log_path, n_lines * 3)

    structured: list[dict] = []
    plain: list[str] = []

    for line in raw_lines:
        parsed = _parse_log_line(line)
        if parsed:
            structured.append(parsed)
        elif line.strip():
            plain.append(line)

    tab_structured, tab_raw = st.tabs(["Structured", "Raw"])

    with tab_structured:
        if not structured:
            st.info("No structured (JSON) log entries found. Showing raw tab instead.")
        else:
            filtered = structured
            if level_filter != "all":
                filtered = [e for e in filtered if e.get("level") == level_filter]
            if text_search:
                search_lower = text_search.lower()
                filtered = [
                    e for e in filtered
                    if search_lower in json.dumps(e).lower()
                ]

            filtered = filtered[-n_lines:]

            errors = sum(1 for e in filtered if e.get("level") == "error")
            warnings = sum(1 for e in filtered if e.get("level") == "warning")

            c1, c2, c3 = st.columns(3)
            c1.metric("Showing", len(filtered))
            c2.metric("Errors", errors)
            c3.metric("Warnings", warnings)

            for entry in reversed(filtered):
                level = entry.get("level", "info")
                icon = _LEVEL_ICONS.get(level, "⚪")
                event = entry.get("event", "")
                ts = entry.get("timestamp", "")
                logger_name = entry.get("logger", "")

                extra = {
                    k: v for k, v in entry.items()
                    if k not in ("level", "event", "timestamp", "logger")
                }

                header = f"{icon} `{ts}` **{event}**"
                if logger_name:
                    header += f"  _{logger_name}_"

                if level == "error":
                    with st.expander(header, expanded=True):
                        if extra:
                            st.json(extra)
                elif extra:
                    with st.expander(header):
                        st.json(extra)
                else:
                    st.markdown(header)

    with tab_raw:
        all_lines = raw_lines[-n_lines:]
        if text_search:
            search_lower = text_search.lower()
            all_lines = [l for l in all_lines if search_lower in l.lower()]

        st.metric("Lines", len(all_lines))
        st.code("\n".join(reversed(all_lines)), language="log")
