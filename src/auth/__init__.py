"""Authentication: validation, password hashing, business logic, sessions."""

from src.auth.service import AuthError, authenticate_user, register_user
from src.auth.session import (
    get_current_user,
    get_session_info,
    is_authenticated,
    login_user,
    logout_user,
    pop_flash_message,
    require_auth,
)

__all__ = [
    "AuthError",
    "authenticate_user",
    "register_user",
    "get_current_user",
    "get_session_info",
    "is_authenticated",
    "login_user",
    "logout_user",
    "pop_flash_message",
    "require_auth",
]
