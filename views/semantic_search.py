"""Professional semantic, keyword, and hybrid document search interface."""

from __future__ import annotations

import html

import streamlit as st

from config import get_settings
from src.auth import require_auth
from src.database.dashboard_repository import get_user_document_chunks
from src.retrieval import BM25IndexUnavailableError, bm25_search, reciprocal_rank_fusion
from src.ui_styles import inject_search_styles
from src.vectorstore import EmbeddingError, get_qdrant_client, semantic_search

user = require_auth()
inject_search_styles()

st.markdown(
    """
    <div class="ida-search-hero">
      <h1>Search Your Documents</h1>
      <p>Find accurate answers and relevant information across your uploaded documents.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

settings = get_settings()
st.markdown('<div class="ida-search-actions">', unsafe_allow_html=True)
query = st.text_input(
    "Document search",
    placeholder="What would you like to know?",
    label_visibility="collapsed",
)
search = st.button("Search Documents", type="primary", use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)

search_style = "Best overall"
top_k = 5
rrf_constant = float(settings.rrf_constant)

method_map = {"Best overall": "Hybrid", "Concepts": "Dense", "Exact words": "BM25"}
method = method_map[search_style]

if search:
    if not (query or "").strip():
        st.warning("Please enter a question or topic to search.")
    else:
        client = None
        try:
            chunks = get_user_document_chunks(user.id)
            if not chunks:
                st.markdown(
                    '<div class="ida-empty"><strong>No documents are available yet.</strong><br>'
                    "Upload a document and try your search again.</div>",
                    unsafe_allow_html=True,
                )
            else:
                candidate_limit = top_k * 3 if method == "Hybrid" else top_k
                with st.spinner("Searching your documents..."):
                    dense_results = []
                    bm25_results = []
                    if method in ("Dense", "Hybrid"):
                        client = get_qdrant_client()
                        dense_results = semantic_search(
                            client, query, user.id, candidate_limit
                        )
                    if method in ("BM25", "Hybrid"):
                        bm25_results = bm25_search(
                            query, chunks, user_id=user.id, top_k=candidate_limit
                        )

                    if method == "Hybrid":
                        results = reciprocal_rank_fusion(
                            dense_results,
                            bm25_results,
                            rrf_constant=rrf_constant,
                            top_k=top_k,
                        )
                    elif method == "Dense":
                        results = dense_results
                    else:
                        results = bm25_results

                if not results:
                    st.markdown(
                        '<div class="ida-empty"><strong>No relevant results found.</strong><br>'
                        "Try using different words or a broader question.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="ida-results-heading">Relevant Results</div>',
                        unsafe_allow_html=True,
                    )
                    for index, result in enumerate(results, start=1):
                        document = html.escape(
                            str(result.get("document_name", "Unknown document"))
                        )
                        page = html.escape(
                            str(result.get("page_number") or "Not available")
                        )
                        if index <= 2:
                            relevance = "Strong match"
                        elif index <= 5:
                            relevance = "Relevant"
                        else:
                            relevance = "Possible match"
                        st.markdown(
                            f"""
                            <div class="ida-result-card">
                              <div class="ida-result-top">
                                <div>
                                  <div class="ida-result-document">{document}</div>
                                  <div class="ida-result-page">Page {page}</div>
                                </div>
                                <div class="ida-relevance">{relevance}</div>
                              </div>
                              <div class="ida-source">Source reference: {document}, page {page}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
        except ValueError as exc:
            st.warning(f"We couldn't complete that search. {exc}")
        except (EmbeddingError, BM25IndexUnavailableError) as exc:
            st.error(f"We couldn't complete that search. {exc}")
        except Exception as exc:
            st.error(f"We couldn't complete that search. Please try again. Details: {exc}")
        finally:
            if client is not None:
                client.close()
