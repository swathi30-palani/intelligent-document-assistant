"""Authenticated Phase 3 dashboard."""

from __future__ import annotations

import hashlib
from pathlib import Path

import streamlit as st

from src.auth import require_auth
from src.database.dashboard_repository import (
    add_document,
    count_conversations,
    count_documents,
    get_document_by_hash,
    recent_conversations,
    recent_documents,
    store_document_chunks,
    update_document_chunk_count,
)
from src.ingestion import PDFValidationError, chunk_pdf_pages, extract_pdf_pages
from config import get_settings
from src.vectorstore import EmbeddingError, document_is_indexed, get_qdrant_client, index_document_chunks

user = require_auth()

st.title(f"Welcome, {user.full_name}!")
st.caption("Your document workspace overview")

document_count = count_documents(user.id)
conversation_count = count_conversations(user.id)

c1, c2 = st.columns(2)
with c1:
    st.markdown('<div class="ida-card">', unsafe_allow_html=True)
    st.metric("Total documents", document_count)
    st.markdown('</div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="ida-card">', unsafe_allow_html=True)
    st.metric("Conversations", conversation_count)
    st.markdown('</div>', unsafe_allow_html=True)

st.write("")
left, right = st.columns([3, 2], gap="large")

with left:
    st.subheader("Recent documents")
    documents = recent_documents(user.id)
    if documents:
        for document in documents:
            st.markdown(
                f"""
                <div class="ida-card">
                    <strong>📄 {document["filename"]}</strong>
                    <div class="ida-muted">Uploaded {document["uploaded_at"]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
    else:
        st.markdown(
            '<div class="ida-empty">No documents uploaded yet.<br>Use Quick upload to add your first document.</div>',
            unsafe_allow_html=True,
        )

with right:
    st.subheader("Recent chats")
    conversations = recent_conversations(user.id)
    if conversations:
        for conversation in conversations:
            st.markdown(
                f"""
                <div class="ida-card">
                    <strong>💬 Conversation</strong>
                    <div class="ida-muted">{conversation["message_count"]} messages · {conversation["updated_at"]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
    else:
        st.markdown(
            '<div class="ida-empty">No chat history yet.<br>Your conversations will appear here.</div>',
            unsafe_allow_html=True,
        )

st.write("")
action1, action2 = st.columns(2)
if action1.button("Upload document", type="primary", use_container_width=True):
    st.session_state["quick_upload_open"] = not st.session_state.get(
        "quick_upload_open", False
    )
if action2.button("Open AI Assistant", use_container_width=True):
    st.switch_page("views/ai_assistant.py")

if st.session_state.get("quick_upload_open", False):
    upload_notice = st.session_state.pop("dashboard_upload_notice", None)
    if upload_notice:
        st.success(upload_notice)
    duplicate_notice = st.session_state.pop("dashboard_duplicate_notice", None)
    if duplicate_notice:
        st.warning(duplicate_notice)
    indexing_error = st.session_state.pop("dashboard_indexing_error", None)
    if indexing_error:
        st.error(indexing_error)

    defaults = get_settings()
    uploader_generation = st.session_state.get("dashboard_uploader_generation", 0)
    uploaded = st.file_uploader(
        "Choose a PDF",
        type=["pdf"],
        key=f"dashboard_uploader_{uploader_generation}",
    )
    if uploaded is not None:
        if uploaded.size == 0:
            st.error("The selected PDF is empty.")
            st.stop()
        pdf_bytes = uploaded.getvalue()
        file_hash = hashlib.sha256(pdf_bytes).hexdigest()
        existing_document = get_document_by_hash(user.id, file_hash)
        if existing_document:
            st.session_state["dashboard_duplicate_notice"] = (
                f"Duplicate PDF detected: '{uploaded.name}' has already been uploaded "
                f"and indexed (document ID {existing_document['id']})."
            )
            st.session_state["dashboard_uploader_generation"] = uploader_generation + 1
            st.rerun()
        try:
            pages = extract_pdf_pages(pdf_bytes)
        except PDFValidationError as exc:
            st.error(str(exc))
            st.stop()

        upload_dir = Path("data") / "uploads" / str(user.id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        destination = upload_dir / uploaded.name
        counter = 1
        while destination.exists():
            destination = upload_dir / f"{destination.stem}_{counter}{destination.suffix}"
            counter += 1
        destination.write_bytes(uploaded.getbuffer())
        document_id = add_document(user.id, uploaded.name, destination, file_hash)
        chunks = chunk_pdf_pages(
            pages,
            document_id,
            uploaded.name,
            int(defaults.chunk_size),
            int(defaults.chunk_overlap),
        )
        store_document_chunks(chunks, user.id)
        update_document_chunk_count(document_id, user.id, len(chunks))
        index_message = ""
        indexing_error_message = None
        if chunks:
            try:
                qdrant = get_qdrant_client()
                if document_is_indexed(qdrant, user.id, document_id):
                    index_message = "Document was already indexed."
                else:
                    indexed = index_document_chunks(
                        qdrant,
                        user_id=user.id,
                        document_id=document_id,
                        document_name=uploaded.name,
                        chunks=chunks,
                    )
                    index_message = "Document indexing completed."
                qdrant.close()
            except EmbeddingError as exc:
                index_message = f"Indexing failed: {exc}"
                indexing_error_message = f"Indexing failed: {exc}"
            except Exception as exc:
                index_message = f"Indexing failed: {exc}"
                indexing_error_message = f"Indexing failed: {exc}"
        st.session_state["dashboard_upload_notice"] = (
            f"Uploaded {uploaded.name}: {len(pages)} page(s). "
            f"{index_message if indexing_error_message is None else 'PDF processing completed.'}"
        )
        if indexing_error_message:
            st.session_state["dashboard_indexing_error"] = indexing_error_message
        st.session_state["dashboard_uploader_generation"] = uploader_generation + 1
        st.rerun()
