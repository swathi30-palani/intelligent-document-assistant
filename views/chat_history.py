"""User chat history."""

from __future__ import annotations

import streamlit as st

from src.auth import require_auth
from src.database.dashboard_repository import delete_chat_session, get_chat_messages, get_chat_sessions

user = require_auth()
st.title("Chat History")
st.caption("Review conversations created in the AI Assistant.")

sessions = get_chat_sessions(user.id)
if not sessions:
    st.info("No conversations yet.")
else:
    for session in sessions:
        title = session.get("title") or "New conversation"
        with st.expander(f"{title} · {session['message_count']} messages"):
            for message in get_chat_messages(user.id, session["session_id"]):
                content = message["content"]
                if "\n__IDA_SOURCES__" in content:
                    content = content.split("\n__IDA_SOURCES__", 1)[0]
                st.markdown(
                    f"**{'You' if message['role'] == 'user' else 'Assistant'}:** {content}"
                )
            if st.button("Delete conversation", key=f"delete_chat_{session['session_id']}"):
                delete_chat_session(user.id, session["session_id"])
                st.rerun()
