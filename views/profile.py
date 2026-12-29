"""User profile page."""

from __future__ import annotations

import streamlit as st

from src.auth import require_auth
from src.auth.validators import (
    ValidationError,
    validate_email_address,
    validate_full_name,
)
from src.database import DuplicateEmailError, update_user_profile

def render_profile() -> None:
    user = require_auth()
    st.title("My Profile")
    st.caption("Manage your account information")

    with st.container(border=True):
        st.subheader("Personal information")
        with st.form("profile_form"):
            full_name = st.text_input("Full name", value=user.full_name)
            email = st.text_input("Email", value=user.email)
            submitted = st.form_submit_button("Save changes", type="primary")

        if submitted:
            try:
                cleaned_name = validate_full_name(full_name)
                cleaned_email = validate_email_address(email)
            except ValidationError as exc:
                st.error(str(exc))
            else:
                try:
                    update_user_profile(user.id, cleaned_name, cleaned_email)
                except DuplicateEmailError:
                    st.error("An account with this email already exists.")
                else:
                    st.success("Profile updated.")
                    st.rerun()

    with st.container(border=True):
        st.subheader("Account")
        st.write(f"**Member since:** {user.created_at[:10]} UTC")


if __name__ == "__main__":
    render_profile()
