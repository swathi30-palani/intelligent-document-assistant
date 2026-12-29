"""Smoke tests for configuration and the SQLite bootstrap."""

import sqlite3

from config import (
    get_database_config,
    get_gemini_config,
    get_huggingface_config,
    get_qdrant_config,
    get_settings,
    is_placeholder,
)
from src.database import init_db


def test_placeholder_detection():
    assert is_placeholder("")
    assert is_placeholder("your_gemini_api_key_here")
    assert not is_placeholder("AIzaSyRealLookingKey")


def test_settings_defaults_load():
    s = get_settings()
    assert s.chunk_overlap < s.chunk_size
    assert s.rerank_top_n <= s.retrieval_top_k


def test_service_configs_build():
    assert get_gemini_config().model
    assert get_qdrant_config().collection
    assert get_huggingface_config().embedding_dim > 0
    assert get_database_config().db_path.name.endswith(".db")


def test_init_db_creates_tables(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)
    conn = sqlite3.connect(db_file)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert {"documents", "chat_history"} <= tables
