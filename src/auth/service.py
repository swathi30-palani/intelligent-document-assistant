"""Registration and login business logic (no Streamlit code in here)."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from config import get_settings
from src.auth.security import (
    MAX_PASSWORD_BYTES,
    burn_verification_time,
    hash_password,
    verify_password,
)
from src.auth.validators import (
    ValidationError,
    normalize_email,
    validate_email_address,
    validate_full_name,
    validate_password,
)
from src.database.user_repository import (
    DuplicateEmailError,
    User,
    create_user,
    get_user_by_email,
)
from src.utils import get_logger

logger = get_logger(__name__)

GENERIC_LOGIN_ERROR = "Invalid email or password."


class AuthError(Exception):
    """Raised with one or more user-facing messages."""

    def __init__(self, messages: str | list[str]):
        self.messages = [messages] if isinstance(messages, str) else list(messages)
        super().__init__("; ".join(self.messages))


# ---------------------------------------------------------------- throttling
# Failed-login tracking is kept in server memory and shared by all browser
# sessions. It slows down password guessing; it resets if the server restarts.
_failed_attempts: dict[str, list[float]] = {}
_throttle_lock = threading.Lock()


def reset_login_throttle() -> None:
    with _throttle_lock:
        _failed_attempts.clear()


def _recent_failures(key: str, now: float) -> list[float]:
    window = get_settings().lockout_minutes * 60
    recent = [t for t in _failed_attempts.get(key, []) if now - t < window]
    if recent:
        _failed_attempts[key] = recent
    else:
        _failed_attempts.pop(key, None)
    return recent


def _check_not_locked(key: str) -> None:
    settings = get_settings()
    now = time.time()
    with _throttle_lock:
        recent = _recent_failures(key, now)
        if len(recent) >= settings.max_failed_logins:
            wait = int(settings.lockout_minutes * 60 - (now - recent[0])) + 1
            minutes = max(1, -(-wait // 60))
            raise AuthError(
                f"Too many failed login attempts. Please try again in {minutes} minute(s)."
            )


def _record_failure(key: str) -> None:
    with _throttle_lock:
        _failed_attempts.setdefault(key, []).append(time.time())


def _clear_failures(key: str) -> None:
    with _throttle_lock:
        _failed_attempts.pop(key, None)


# ------------------------------------------------------------------ actions
def register_user(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    db_path: Path | None = None,
) -> User:
    """Validate input and create an account. Raises AuthError with all problems."""
    errors: list[str] = []

    cleaned_name = ""
    try:
        cleaned_name = validate_full_name(full_name)
    except ValidationError as exc:
        errors.append(str(exc))

    normalized_email = ""
    try:
        normalized_email = validate_email_address(email)
    except ValidationError as exc:
        errors.append(str(exc))

    password_problems = validate_password(password)
    errors.extend(password_problems)
    if not password_problems and password != confirm_password:
        errors.append("Passwords do not match.")

    if errors:
        raise AuthError(errors)

    if get_user_by_email(normalized_email, db_path) is not None:
        raise AuthError("An account with this email already exists.")

    try:
        user = create_user(cleaned_name, normalized_email, hash_password(password), db_path)
    except DuplicateEmailError:  # two sign-ups racing each other
        raise AuthError("An account with this email already exists.") from None

    logger.info("Registered new user id=%s", user.id)
    return user


def authenticate_user(email: str, password: str, db_path: Path | None = None) -> User:
    """Return the user for valid credentials, otherwise raise AuthError.

    The error text is identical for "unknown email" and "wrong password".
    """
    key = normalize_email(email)
    if not key or not password:
        raise AuthError(GENERIC_LOGIN_ERROR)

    _check_not_locked(key)

    user = get_user_by_email(key, db_path)
    password_ok = False
    if user is None or len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        burn_verification_time(password)
    else:
        password_ok = verify_password(password, user.hashed_password)

    if user is None or not password_ok:
        _record_failure(key)
        logger.warning("Failed login attempt")
        raise AuthError(GENERIC_LOGIN_ERROR)

    _clear_failures(key)
    logger.info("User id=%s logged in", user.id)
    return user
