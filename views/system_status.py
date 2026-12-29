"""System status page (Phase 1 dashboard, now behind login)."""

from __future__ import annotations

import streamlit as st

from config import (
    get_database_config,
    get_gemini_config,
    get_huggingface_config,
    get_qdrant_config,
    get_settings,
)
from src.auth import require_auth

def check_qdrant() -> tuple[bool, str]:
    cfg = get_qdrant_config()
    client = None
    try:
        from qdrant_client.models import Distance, PointStruct, VectorParams
        from src.vectorstore import get_qdrant_client
        client = get_qdrant_client()
        test_collection = "ida_connection_test"
        if client.collection_exists(test_collection):
            client.delete_collection(test_collection)
        client.create_collection(
            collection_name=test_collection,
            vectors_config=VectorParams(size=3, distance=Distance.COSINE),
        )
        client.upsert(
            collection_name=test_collection,
            points=[PointStruct(id=1, vector=[1.0, 0.0, 0.0], payload={"test": True})],
        )
        response = client.query_points(
            collection_name=test_collection,
            query=[1.0, 0.0, 0.0],
            limit=1,
        )
        if not response.points or response.points[0].id != 1:
            return False, "Local Qdrant search did not return the inserted test point."
        names = [c.name for c in client.get_collections().collections]
        return True, (
            f"Persistent local storage ready at {cfg.path}; test insert/search passed. "
            f"Collections: {names or 'none yet'}"
        )
    except Exception as exc:  # noqa: BLE001 - show any connection problem to the user
        return False, f"Connection failed: {exc}"
    finally:
        if client is not None:
            client.close()


def check_gemini() -> tuple[bool, str]:
    cfg = get_gemini_config()
    if not cfg.is_configured:
        return False, "GEMINI_API_KEY is not set in .env"
    try:
        from google import genai

        client = genai.Client(api_key=cfg.api_key)
        client.models.get(model=cfg.model)
        return True, f"Key accepted. Model '{cfg.model}' is available."
    except Exception as exc:  # noqa: BLE001
        return False, f"Check failed: {exc}"


def render_system_status() -> None:
    require_auth()
    settings = get_settings()
    gemini = get_gemini_config()
    qdrant = get_qdrant_config()
    hf = get_huggingface_config()

    st.title("System Status")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Google Gemini", "Configured" if gemini.is_configured else "Not configured")
    col2.metric("Qdrant Local", "Ready" if qdrant.is_configured else "Not configured")
    col3.metric("Hugging Face token", "Set" if hf.has_token else "Optional")
    col4.metric("SQLite", "Ready")

    with st.expander("Storage and service settings", expanded=True):
        st.json(
            {
                "gemini_model": gemini.model,
                "qdrant_collection": qdrant.collection,
                "qdrant_storage_path": str(qdrant.path),
                "sqlite_db_path": str(get_database_config().db_path),
                "session_timeout_minutes": settings.session_timeout_minutes,
            }
        )

    with st.expander("RAG evaluation framework"):
        st.write(
            "The evaluation module reports retrieval precision/recall/MRR, "
            "citation coverage, and heuristic source grounding overlap."
        )

    st.subheader("Connection checks")
    c1, c2 = st.columns(2)
    if c1.button("Test Qdrant local storage"):
        with st.spinner("Opening persistent local storage..."):
            ok, msg = check_qdrant()
        (st.success if ok else st.warning)(msg)
    if c2.button("Test Gemini API key"):
        with st.spinner("Contacting Gemini..."):
            ok, msg = check_gemini()
        (st.success if ok else st.warning)(msg)


if __name__ == "__main__":
    render_system_status()
