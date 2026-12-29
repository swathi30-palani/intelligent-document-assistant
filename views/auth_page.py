"""Login / registration page (the only page visible when logged out)."""

from __future__ import annotations

import streamlit as st

from src.auth import (
    AuthError,
    authenticate_user,
    login_user,
    pop_flash_message,
    register_user,
)
from src.auth.validators import PASSWORD_RULES

st.title("📄 Intelligent Document Assistant")
st.caption("Hybrid RAG with Re-ranking using Qdrant")

flash = pop_flash_message()
if flash:
    st.info(flash)

login_tab, register_tab = st.tabs(["🔐 Log in", "📝 Register"])

with login_tab:
    with st.form("login_form"):
        login_email = st.text_input("Email", key="login_email")
        login_password = st.text_input("Password", type="password", key="login_password")
        login_submitted = st.form_submit_button("Log in", type="primary")

    if login_submitted:
        try:
            user = authenticate_user(login_email, login_password)
        except AuthError as exc:
            st.error(exc.messages[0])
        else:
            login_user(user)
            st.rerun()

with register_tab:
    st.caption(PASSWORD_RULES)
    with st.form("register_form"):
        reg_name = st.text_input("Full name", key="reg_name")
        reg_email = st.text_input("Email", key="reg_email")
        reg_password = st.text_input("Password", type="password", key="reg_password")
        reg_confirm = st.text_input("Confirm password", type="password", key="reg_confirm")
        reg_submitted = st.form_submit_button("Create account", type="primary")

    if reg_submitted:
        try:
            register_user(reg_name, reg_email, reg_password, reg_confirm)
        except AuthError as exc:
            for message in exc.messages:
                st.error(message)
        else:
            st.success("Account created! Switch to the **Log in** tab to sign in.")
