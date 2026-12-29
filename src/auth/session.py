"""Streamlit session management.

Auth state lives in ``st.session_state`` (server-side, one per browser tab).
It holds only a random session id and the user id - never the password or
its hash. A session ends on logout, after idle timeout, or if the user's
account no longer exists. A new session id is issued on every login.
"""

from __future__ import annotations

import secrets
import time

import streamlit as st

from config import get_settings
from src.database.user_repository import User, get_user_by_id

AUTH_KEY = "auth"
FLASH_KEY = "flash_message"


def login_user(user: User) -> None:
    """Start a fresh authenticated session for ``user``."""
    st.session_state.clear()  # drop anything left over from before login
    now = time.time()
    st.session_state[AUTH_KEY] = {
        "session_id": secrets.token_urlsafe(32),
        "user_id": user.id,
        "login_at": now,
        "last_active": now,
    }


def logout_user(message: str | None = None) -> None:
    """End the session and wipe all per-user state."""
    st.session_state.clear()
    if message:
        st.session_state[FLASH_KEY] = message


def get_current_user() -> User | None:
    """Return the logged-in user, or None. Enforces idle timeout."""
    auth = st.session_state.get(AUTH_KEY)
    if not auth:
        return None

    timeout = get_settings().session_timeout_minutes * 60
    if time.time() - auth["last_active"] > timeout:
        logout_user("Your session expired due to inactivity. Please log in again.")
        return None

    user = get_user_by_id(auth["user_id"])
    if user is None:
        logout_user("Your account could not be found. Please log in again.")
        return None

    auth["last_active"] = time.time()  # sliding idle window
    return user


def is_authenticated() -> bool:
    return get_current_user() is not None


def get_session_info() -> dict | None:
    """Non-sensitive session details for display (start time, id prefix)."""
    auth = st.session_state.get(AUTH_KEY)
    if not auth:
        return None
    return {"login_at": auth["login_at"], "session_id": auth["session_id"]}


def require_auth() -> User:
    """Guard for protected pages: stop rendering unless a user is logged in."""
    user = get_current_user()
    if user is None:
        st.warning("Please log in to view this page.")
        st.stop()
    return user


def pop_flash_message() -> str | None:
    return st.session_state.pop(FLASH_KEY, None)
