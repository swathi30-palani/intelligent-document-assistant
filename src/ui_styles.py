"""Shared presentation styles for document search pages."""

from __future__ import annotations

import streamlit as st


def inject_search_styles() -> None:
    st.markdown(
        """
        <style>
        .ida-search-hero { max-width: 980px; margin: 0 auto 1.35rem auto; }
        .ida-search-hero h1 { color: #172033; font-size: 2.15rem; line-height: 1.15; margin-bottom: .45rem; }
        .ida-search-hero p { color: #64748B; font-size: 1.02rem; margin: 0; }
        .ida-search-actions { max-width: 980px; margin: 0 auto 1.8rem auto; }
        .ida-results-heading { max-width: 980px; margin: 1.8rem auto .75rem auto; color: #172033; font-size: 1.25rem; font-weight: 700; }
        .ida-result-card { max-width: 980px; margin: 0 auto .9rem auto; background: #FFFFFF; border: 1px solid #E8EDF5; border-radius: 16px; padding: 1.15rem 1.25rem; box-shadow: 0 8px 24px rgba(15,23,42,.055); }
        .ida-result-top { display:flex; justify-content:space-between; gap:1rem; align-items:flex-start; }
        .ida-result-document { color:#172033; font-size:1.0rem; font-weight:700; overflow-wrap:anywhere; }
        .ida-result-page { color:#64748B; font-size:.86rem; margin-top:.18rem; }
        .ida-relevance { flex:none; background:#EEF7FF; color:#2563EB; border-radius:999px; padding:.28rem .65rem; font-size:.78rem; font-weight:700; }
        .ida-result-text { color:#334155; line-height:1.65; margin:.85rem 0 .7rem 0; }
        .ida-source { color:#64748B; font-size:.82rem; }
        .ida-empty { max-width:980px; margin:1.2rem auto; text-align:center; background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:16px; color:#64748B; padding:2.2rem 1.2rem; }
        .ida-search-actions [data-testid="stTextInput"] input { min-height:52px; border-radius:12px; font-size:1rem; }
        .ida-search-actions [data-testid="stButton"] button { min-height:52px; border-radius:12px; font-weight:700; }
        [data-testid="stExpander"] { max-width:980px; margin:.75rem auto; }
        @media (max-width: 768px) {
          .ida-search-hero h1 { font-size:1.75rem; }
          .ida-result-top { flex-direction:column; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
