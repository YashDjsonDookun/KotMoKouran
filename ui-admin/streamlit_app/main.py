import importlib.util
from pathlib import Path

import streamlit as st

from app.streamlit_admin_auth import (
    admin_password_from_env,
    admin_require_password_enabled,
    verify_admin_password,
)

st.set_page_config(
    page_title="KotMoKouran Admin",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

_ADMIN_SESSION_KEY = "_kotmokouran_admin_ok"

if admin_require_password_enabled() and not admin_password_from_env():
    st.error(
        "Admin is configured to require a password, but **KOTMOKOURAN_ADMIN_PASSWORD** is not set. "
        "Set it in the environment (or `.env` for Compose) and restart."
    )
    st.stop()

_admin_pw = admin_password_from_env()
if _admin_pw and not st.session_state.get(_ADMIN_SESSION_KEY):
    st.title("KotMoKouran Admin")
    st.caption(
        "This console can access **all user accounts**, jobs, and configuration "
        "(multi-user PWA / API). Sign in to continue."
    )
    with st.form("admin_login"):
        attempt = st.text_input(
            "Admin password",
            type="password",
            autocomplete="current-password",
        )
        submitted = st.form_submit_button("Continue", type="primary")
    if submitted:
        if verify_admin_password(attempt, _admin_pw):
            st.session_state[_ADMIN_SESSION_KEY] = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    st.stop()

_PAGES_DIR = Path(__file__).parent / "_pages"
_PAGE_MODULES = {
    "Dashboard": "dashboard",
    "Users & accounts": "users_control",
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
if _admin_pw:
    if st.sidebar.button("Log out", use_container_width=True):
        st.session_state[_ADMIN_SESSION_KEY] = False
        st.rerun()
    st.sidebar.markdown("---")
else:
    st.sidebar.warning(
        "**No admin password set.** Anyone who can reach this port can use this console. "
        "Set **KOTMOKOURAN_ADMIN_PASSWORD** "
        "(and optionally **KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1**)."
    )
    st.sidebar.markdown("---")
selection = st.sidebar.radio("Navigation", list(_PAGE_MODULES.keys()))
st.sidebar.markdown("---")
st.sidebar.caption("KotMoKouran v0.1.0")

_mod_name = _PAGE_MODULES[selection]
_spec = importlib.util.spec_from_file_location(_mod_name, _PAGES_DIR / f"{_mod_name}.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_mod.render()
