"""Streamlit entry point and page router for the Intelligent Document Assistant.

Run with:  streamlit run app.py

Access control: logged-out visitors are only given the login/register page.
The protected pages are never registered for them, so they cannot be opened
(each protected page also calls ``require_auth()`` as a second safeguard).
"""

from __future__ import annotations

import streamlit as st

from src.auth import get_current_user, logout_user
from src.database import init_db
from src.utils import get_logger

logger = get_logger(__name__)

st.set_page_config(
    page_title="Intelligent Document Assistant",
    page_icon="📄",
    layout="wide",
)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { background: #111827; }
    [data-testid="stSidebar"] * { color: #E5E7EB; }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.35rem; }
    [data-testid="stSidebar"] [data-testid="stHeader"] { color: #F9FAFB; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: 0.25rem; }
    [data-testid="stSidebar"] [role="radio"] { padding: 0.35rem 0.5rem; border-radius: 0.55rem; }
    .ida-card { background: #fff; border: 1px solid #E5E7EB; border-radius: 14px; padding: 1.1rem; box-shadow: 0 4px 16px rgba(15,23,42,.05); }
    .ida-muted { color: #6B7280; }
    .ida-empty { text-align:center; padding:2.2rem 1rem; border:1px dashed #CBD5E1; border-radius:12px; color:#64748B; background:#F8FAFC; }
    .ida-brand { color:#F9FAFB !important; font-size:1.05rem; font-weight:700; margin-bottom:.15rem; }
    .ida-user { color:#9CA3AF !important; font-size:.82rem; }
    @media (max-width: 768px) {
      .ida-card { margin-bottom: .75rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()  # creates the SQLite file/tables if needed (cheap and idempotent)

user = get_current_user()

if user is None:
    page = st.navigation(
        [st.Page("views/auth_page.py", title="Log in", icon="🔐")],
        position="hidden",
    )
else:
    page = st.navigation(
        [
            st.Page("views/welcome.py", title="Dashboard", icon="🏠", default=True),
            st.Page("views/my_documents.py", title="My Documents", icon="📚"),
            st.Page("views/ai_assistant.py", title="AI Assistant", icon="🤖"),
            st.Page("views/chat_history.py", title="Chat History", icon="💬"),
            st.Page("views/settings.py", title="Settings", icon="⚙️"),
        ]
    )
    with st.sidebar:
        st.markdown('<div class="ida-brand">Intelligent Document Assistant</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="ida-user">{user.full_name}<br>{user.email}</div>', unsafe_allow_html=True)
        st.divider()
        st.button("Log out", key="logout_button", on_click=logout_user, width="stretch")

page.run()
