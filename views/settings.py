"""Consolidated settings experience."""

from __future__ import annotations

import streamlit as st

from src.auth import logout_user, require_auth

require_auth()
st.title("Settings")
st.caption("Manage your profile and workspace.")

tabs = st.tabs(["My Profile", "Account Settings", "System Status"])

with tabs[0]:
    from views.profile import render_profile

    render_profile()

with tabs[1]:
    st.subheader("Preferences")
    st.toggle(
        "Show document activity",
        value=st.session_state.get("show_document_activity", True),
        key="settings_show_document_activity",
    )
    st.toggle(
        "Enable interface tips",
        value=st.session_state.get("enable_interface_tips", True),
        key="settings_enable_interface_tips",
    )
    st.caption("Preferences apply to this session.")

    st.divider()
    st.subheader("Session")
    st.write("Sign out from this browser session.")
    st.button("Log out", key="settings_logout", on_click=logout_user, type="primary")

with tabs[2]:
    from views.system_status import render_system_status

    render_system_status()
