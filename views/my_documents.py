"""User document management."""

from __future__ import annotations

import streamlit as st

from src.auth import require_auth
from src.database.dashboard_repository import delete_document, recent_documents

user = require_auth()
st.title("My Documents")
st.caption("Manage documents uploaded to your account.")

documents = recent_documents(user.id, limit=100)
if not documents:
    st.info("No documents uploaded yet.")
else:
    for document in documents:
        with st.container(border=True):
            col1, col2 = st.columns([4, 1])
            col1.markdown(f"**{document['filename']}**")
            col1.caption(f"Uploaded {document['uploaded_at']}")
            confirm_key = f"confirm_delete_{document['id']}"
            if col2.button("Delete", key=f"delete_{document['id']}"):
                st.session_state[confirm_key] = True
            if st.session_state.get(confirm_key):
                st.warning("Delete this document?")
                yes, no = st.columns(2)
                if yes.button("Confirm delete", key=f"yes_{document['id']}"):
                    delete_document(user.id, int(document["id"]))
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
                if no.button("Cancel", key=f"no_{document['id']}"):
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
