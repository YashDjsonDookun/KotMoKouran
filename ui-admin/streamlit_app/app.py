import importlib.util
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="KotMoKouran Admin",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

_PAGES_DIR = Path(__file__).parent / "_pages"
_PAGE_MODULES = {
    "Dashboard": "dashboard",
    "Sources": "sources",
    "Jobs": "jobs",
    "Event Versions": "event_versions",
    "Saved Addresses": "saved_addresses",
    "Raw Snapshots": "snapshots",
    "Parser Failures": "parser_failures",
    "Address Matching QA": "matching_qa",
    "Alert History": "alert_history",
    "Log Viewer": "log_viewer",
    "Config": "config_page",
}

st.sidebar.title("⚡ KotMoKouran Admin")
st.sidebar.markdown("---")
selection = st.sidebar.radio("Navigation", list(_PAGE_MODULES.keys()))
st.sidebar.markdown("---")
st.sidebar.caption("KotMoKouran v0.1.0")

_mod_name = _PAGE_MODULES[selection]
_spec = importlib.util.spec_from_file_location(_mod_name, _PAGES_DIR / f"{_mod_name}.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_mod.render()
