"""SQLite persistence layer (users, document metadata, chat history)."""

from src.database.connection import get_connection, get_db_path, init_db
from src.database.user_repository import (
    DuplicateEmailError,
    User,
    create_user,
    get_user_by_email,
    get_user_by_id,
    update_user_profile,
)

__all__ = [
    "get_connection",
    "get_db_path",
    "init_db",
    "DuplicateEmailError",
    "User",
    "create_user",
    "get_user_by_email",
    "get_user_by_id",
    "update_user_profile",
]
