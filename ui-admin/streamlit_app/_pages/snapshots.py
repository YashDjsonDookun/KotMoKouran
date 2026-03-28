import difflib
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))


def render():
    st.header("Raw Snapshots")

    raw_dir = _PROJECT_ROOT / "data" / "raw"
    if not raw_dir.exists():
        st.warning("`data/raw/` directory not found.")
        return

    files = sorted(raw_dir.rglob("*.html"), reverse=True)
    if not files:
        st.info("No raw snapshots found. Trigger a fetch from the Sources page.")
        return

    st.metric("Total Snapshots", len(files))

    file_info = []
    for f in files:
        stat = f.stat()
        file_info.append({
            "path": str(f.relative_to(raw_dir)),
            "size_kb": round(stat.st_size / 1024, 1),
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        })
    st.dataframe(file_info[:50], use_container_width=True)

    st.markdown("---")
    st.subheader("Inspect Snapshot")

    file_options = [str(f.relative_to(raw_dir)) for f in files[:50]]
    selected = st.selectbox("Select a snapshot", file_options)
    if selected:
        full_path = raw_dir / selected
        content = full_path.read_text(encoding="utf-8", errors="replace")
        st.caption(f"Size: {len(content):,} chars")
        st.code(content[:10000], language="html")
        if len(content) > 10000:
            st.caption(f"... truncated ({len(content):,} total chars)")

    st.markdown("---")
    st.subheader("Diff Two Snapshots")

    if len(files) >= 2:
        col1, col2 = st.columns(2)
        with col1:
            older = st.selectbox("Older snapshot", file_options[1:], key="diff_older")
        with col2:
            newer = st.selectbox("Newer snapshot", file_options[:len(file_options) - 1], key="diff_newer")

        if st.button("Generate Diff"):
            older_path = raw_dir / older
            newer_path = raw_dir / newer
            older_lines = older_path.read_text(encoding="utf-8", errors="replace").splitlines()
            newer_lines = newer_path.read_text(encoding="utf-8", errors="replace").splitlines()

            diff = list(difflib.unified_diff(
                older_lines[:500], newer_lines[:500],
                fromfile=older, tofile=newer, lineterm=""
            ))
            if diff:
                st.code("\n".join(diff), language="diff")
            else:
                st.info("No differences found (within first 500 lines).")
    else:
        st.info("Need at least 2 snapshots to generate a diff.")

    st.markdown("---")
    st.subheader("Cleanup")

    manifests = sorted(raw_dir.rglob("fetch_manifest.json"), reverse=True)
    if manifests:
        with st.expander("View latest fetch manifest"):
            import json
            try:
                data = json.loads(manifests[0].read_bytes())
                st.json(data[-5:] if len(data) > 5 else data)
                st.caption(f"{len(data)} total entries in {manifests[0].relative_to(raw_dir)}")
            except Exception as e:
                st.error(str(e))
