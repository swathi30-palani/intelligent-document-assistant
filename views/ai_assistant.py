"""User-facing document chatbot."""

from __future__ import annotations

import html
import json
import secrets

import streamlit as st

from config import get_settings
from src.auth import require_auth
from src.database.dashboard_repository import (
    delete_chat_session,
    get_chat_messages,
    get_chat_sessions,
    get_user_document_chunks,
    recent_documents,
    store_chat_message,
)
from src.generation import GenerationError, generate_grounded_answer
from src.reranking import RerankingError, rerank_candidates
from src.retrieval import bm25_search, reciprocal_rank_fusion
from src.vectorstore import EmbeddingError, get_qdrant_client, semantic_search

SOURCES_SENTINEL = "\n__IDA_SOURCES__"


def split_stored_message(content: str) -> tuple[str, list[dict]]:
    if SOURCES_SENTINEL not in content:
        return content, []
    answer, encoded = content.split(SOURCES_SENTINEL, 1)
    try:
        sources = json.loads(encoded)
        return answer.strip(), sources if isinstance(sources, list) else []
    except (json.JSONDecodeError, TypeError):
        return answer.strip(), []


def load_session_messages(user_id: int, session_id: str) -> list[dict]:
    messages = []
    for stored in get_chat_messages(user_id, session_id):
        content, sources = split_stored_message(stored["content"])
        messages.append(
            {"role": stored["role"], "content": content, "sources": sources}
        )
    return messages


user = require_auth()

st.markdown(
    """
    <style>
    .ida-assistant-header { margin-bottom: 1rem; }
    .ida-assistant-header h1 { font-size: 2rem; margin-bottom:.25rem; color:#172033; }
    .ida-assistant-header p { color:#64748B; margin:0; }
    .ida-welcome { max-width:760px; margin:3.5rem auto 2.5rem auto; text-align:center; color:#64748B; }
    .ida-welcome h2 { color:#172033; font-size:1.55rem; }
    .ida-message { width:78%; margin:.55rem 0; padding:.85rem 1rem; border-radius:15px; line-height:1.55; white-space:pre-wrap; }
    .ida-message-user { margin-left:auto; background:#4F46E5; color:white; border-bottom-right-radius:5px; }
    .ida-message-assistant { margin-right:auto; background:#F1F5F9; color:#1E293B; border-bottom-left-radius:5px; }
    .ida-source-list { width:78%; margin:.15rem auto .8rem 0; }
    .ida-selected { color:#64748B; font-size:.86rem; margin:.35rem 0 .8rem 0; }
    [data-testid="stChatInput"] { max-width:980px; margin:0 auto; }
    @media (max-width: 768px) {
      .ida-message, .ida-source-list { width:92%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="ida-assistant-header"><h1>Chat with your Documents</h1>'
    '<p>Ask questions and get accurate answers from your uploaded documents.</p></div>',
    unsafe_allow_html=True,
)

if "assistant_session_id" not in st.session_state:
    st.session_state.assistant_session_id = secrets.token_urlsafe(16)
if "assistant_messages" not in st.session_state:
    st.session_state.assistant_messages = []

top_left, top_right = st.columns([3, 1])
if top_left.button("New Chat", use_container_width=True):
    st.session_state.assistant_session_id = secrets.token_urlsafe(16)
    st.session_state.assistant_messages = []
    st.rerun()
if top_right.button("Clear Chat", use_container_width=True):
    st.session_state.confirm_clear_chat = True

if st.session_state.get("confirm_clear_chat"):
    st.warning("Clear this conversation?")
    yes, no = st.columns(2)
    if yes.button("Yes, clear chat"):
        delete_chat_session(user.id, st.session_state.assistant_session_id)
        st.session_state.assistant_messages = []
        st.session_state.pop("confirm_clear_chat", None)
        st.rerun()
    if no.button("Cancel"):
        st.session_state.pop("confirm_clear_chat", None)
        st.rerun()

sessions = get_chat_sessions(user.id)
session_options = {
    session["title"]: session["session_id"] for session in sessions
}
if session_options:
    previous = st.selectbox("Previous conversations", ["Choose a conversation", *session_options.keys()])
    if previous != "Choose a conversation":
        session_id = session_options[previous]
        if st.session_state.assistant_session_id != session_id:
            st.session_state.assistant_session_id = session_id
            st.session_state.assistant_messages = load_session_messages(user.id, session_id)
            st.rerun()

documents = recent_documents(user.id, limit=100)
document_options = {doc["filename"]: doc["id"] for doc in documents}
selected_names = st.multiselect(
    "Documents",
    list(document_options),
    default=[],
    placeholder="Choose one or more PDFs",
)
if selected_names:
    st.markdown(
        '<div class="ida-selected"><strong>Selected:</strong> '
        + html.escape(", ".join(selected_names))
        + "</div>",
        unsafe_allow_html=True,
    )

if not st.session_state.assistant_messages:
    st.markdown(
        '<div class="ida-welcome"><h2>Hello! Welcome to your AI Document Assistant.</h2>'
        "<p>Select a document and ask me anything about its content.</p></div>",
        unsafe_allow_html=True,
    )

for message in st.session_state.assistant_messages:
    role_class = "ida-message-user" if message["role"] == "user" else "ida-message-assistant"
    escaped = html.escape(str(message["content"]))
    st.markdown(f'<div class="ida-message {role_class}">{escaped}</div>', unsafe_allow_html=True)
    if message["role"] == "assistant" and message.get("sources"):
        st.markdown('<div class="ida-source-list">', unsafe_allow_html=True)
        for index, source in enumerate(message["sources"], start=1):
            name = html.escape(str(source.get("document_name", "Unknown document")))
            page = html.escape(str(source.get("page_number") or "Not available"))
            st.caption(f"[Source {index}] {name} — Page {page}")
        st.markdown("</div>", unsafe_allow_html=True)

question = st.chat_input("Ask about your selected documents")
if question:
    if not selected_names:
        st.warning("Select at least one document before asking a question.")
    else:
        selected_ids = {document_options[name] for name in selected_names}
        st.session_state.assistant_messages.append(
            {"role": "user", "content": question, "sources": []}
        )
        store_chat_message(user.id, st.session_state.assistant_session_id, "user", question)

        client = None
        try:
            settings = get_settings()
            all_chunks = get_user_document_chunks(user.id)
            chunks = [chunk for chunk in all_chunks if chunk["document_id"] in selected_ids]
            if not chunks:
                raise GenerationError(
                    "I couldn't find this information in your selected documents."
                )

            with st.spinner("Finding answers in your documents..."):
                client = get_qdrant_client()
                dense = semantic_search(
                    client,
                    question,
                    user.id,
                    settings.rerank_candidates,
                    document_ids=[int(document_id) for document_id in selected_ids],
                )
                bm25 = bm25_search(
                    question, chunks, user_id=user.id, top_k=settings.rerank_candidates
                )
                fused = reciprocal_rank_fusion(
                    dense, bm25, settings.rrf_constant, settings.rerank_candidates
                )
                for rank, item in enumerate(fused, start=1):
                    item["retrieval_rank"] = rank
                reranked = rerank_candidates(
                    question, fused, settings.rerank_top_n
                )

            if not reranked:
                answer = "I couldn't find this information in your selected documents."
                sources = []
            else:
                # Let Gemini decide whether the retrieved passages actually answer
                # the question; the pipeline should not discard context merely
                # because one retrieval method or reranker has a negative score.
                with st.spinner("Preparing your answer..."):
                    answer = generate_grounded_answer(
                        question,
                        reranked,
                        st.session_state.assistant_messages[:-1],
                    )
                sources = [
                    {
                        "document_name": source.get("document_name"),
                        "page_number": source.get("page_number"),
                    }
                    for source in reranked
                ]

            stored_sources = json.dumps(sources, ensure_ascii=False)
            store_chat_message(
                user.id,
                st.session_state.assistant_session_id,
                "assistant",
                answer + SOURCES_SENTINEL + stored_sources,
            )
            st.session_state.assistant_messages.append(
                {"role": "assistant", "content": answer, "sources": sources}
            )
            st.rerun()
        except (EmbeddingError, RerankingError, GenerationError, ValueError) as exc:
            st.error(f"We couldn't complete that request. {exc}")
        except Exception as exc:
            st.error(f"We couldn't complete that request. Please try again. Details: {exc}")
        finally:
            if client is not None:
                client.close()
