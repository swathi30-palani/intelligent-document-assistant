"""Shared pytest setup: importable project root and an isolated test database."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the app at a throw-away SQLite file with fast bcrypt."""
    from config import get_settings
    from src.auth.service import reset_login_throttle
    from src.database import init_db

    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("BCRYPT_ROUNDS", "10")
    monkeypatch.setenv("SESSION_TIMEOUT_MINUTES", "30")
    get_settings.cache_clear()
    reset_login_throttle()
    init_db()
    yield tmp_path / "test.db"
    get_settings.cache_clear()
    reset_login_throttle()
