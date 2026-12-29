"""Data-access functions for the ``users`` table.

Only this module writes SQL for users. Passwords arrive here already hashed.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from src.database.connection import get_connection


class DuplicateEmailError(Exception):
    """Raised when an account with the same email already exists."""


@dataclass(frozen=True)
class User:
    id: int
    full_name: str
    email: str
    created_at: str
    # Kept out of repr() so it can never leak into logs or tracebacks.
    hashed_password: str = field(default="", repr=False)


_COLUMNS = "id, full_name, email, hashed_password, created_at"


def _to_user(row: sqlite3.Row | None) -> User | None:
    if row is None:
        return None
    return User(
        id=row["id"],
        full_name=row["full_name"],
        email=row["email"],
        created_at=row["created_at"],
        hashed_password=row["hashed_password"],
    )


def create_user(
    full_name: str,
    email: str,
    hashed_password: str,
    db_path: Path | None = None,
) -> User:
    """Insert a user. ``email`` must already be normalised (lower-case)."""
    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO users (full_name, email, hashed_password) VALUES (?, ?, ?)",
                (full_name, email, hashed_password),
            )
            row = conn.execute(
                f"SELECT {_COLUMNS} FROM users WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise DuplicateEmailError(email) from exc
    user = _to_user(row)
    assert user is not None
    return user


def get_user_by_email(email: str, db_path: Path | None = None) -> User | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            f"SELECT {_COLUMNS} FROM users WHERE email = ?", (email,)
        ).fetchone()
    return _to_user(row)


def get_user_by_id(user_id: int, db_path: Path | None = None) -> User | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            f"SELECT {_COLUMNS} FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return _to_user(row)


def update_user_profile(
    user_id: int,
    full_name: str,
    email: str,
    db_path: Path | None = None,
) -> User:
    """Update mutable profile fields and return the refreshed user."""
    try:
        with get_connection(db_path) as conn:
            conn.execute(
                "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
                (full_name, email, user_id),
            )
            row = conn.execute(
                f"SELECT {_COLUMNS} FROM users WHERE id = ?", (user_id,)
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise DuplicateEmailError(email) from exc
    user = _to_user(row)
    assert user is not None
    return user
