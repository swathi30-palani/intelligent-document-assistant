"""SQLite database configuration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import PROJECT_ROOT, get_settings


@dataclass(frozen=True)
class DatabaseConfig:
    db_path: Path


def get_database_config() -> DatabaseConfig:
    """Resolve the SQLite path (relative paths are relative to the project root)."""
    raw = Path(get_settings().sqlite_db_path)
    path = raw if raw.is_absolute() else PROJECT_ROOT / raw
    return DatabaseConfig(db_path=path)
