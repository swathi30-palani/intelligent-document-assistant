"""Password hashing with bcrypt. Plain-text passwords are never stored."""

from __future__ import annotations

import bcrypt

from config import get_settings

# bcrypt only uses the first 72 bytes of a password.
MAX_PASSWORD_BYTES = 72

_dummy_hash: str | None = None


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash (the salt is embedded in the result)."""
    salt = bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    """Check a password against a stored hash. Never raises on bad input."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def burn_verification_time(password: str) -> None:
    """Spend the same time as a real check.

    Called when the email is unknown so response time does not reveal
    whether an account exists.
    """
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("dummy-password-for-timing")
    verify_password(password[:MAX_PASSWORD_BYTES], _dummy_hash)
