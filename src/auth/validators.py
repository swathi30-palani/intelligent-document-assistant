"""Input validation for registration and login."""

from __future__ import annotations

import re

from email_validator import EmailNotValidError, validate_email

from src.auth.security import MAX_PASSWORD_BYTES

MIN_PASSWORD_LENGTH = 8
MAX_NAME_LENGTH = 100
MAX_EMAIL_LENGTH = 254

PASSWORD_RULES = (
    f"At least {MIN_PASSWORD_LENGTH} characters, with an uppercase letter, "
    "a lowercase letter, a number and a special character."
)

# Starts with a letter (any language); then letters, spaces, . ' or -
_NAME_PATTERN = re.compile(r"^[^\W\d_](?:[^\W\d_]|[ .'\-])*$")


class ValidationError(ValueError):
    """A single user-facing validation problem."""


def validate_full_name(full_name: str) -> str:
    """Return the cleaned name or raise ValidationError."""
    cleaned = " ".join((full_name or "").split())
    if len(cleaned) < 2:
        raise ValidationError("Full name must be at least 2 characters.")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise ValidationError(f"Full name must be at most {MAX_NAME_LENGTH} characters.")
    if not _NAME_PATTERN.match(cleaned):
        raise ValidationError("Full name may contain only letters, spaces, . ' and -.")
    return cleaned


def normalize_email(email: str) -> str:
    """Trim and lower-case an email so duplicates are detected reliably."""
    return (email or "").strip().lower()


def validate_email_address(email: str) -> str:
    """Return the normalised email or raise ValidationError."""
    normalized = normalize_email(email)
    if not normalized:
        raise ValidationError("Email is required.")
    if len(normalized) > MAX_EMAIL_LENGTH:
        raise ValidationError("Email is too long.")
    try:
        result = validate_email(normalized, check_deliverability=False)
    except EmailNotValidError:
        raise ValidationError("Please enter a valid email address.") from None
    return result.normalized.lower()


def validate_password(password: str) -> list[str]:
    """Return a list of unmet password rules (empty list means valid)."""
    password = password or ""
    problems: list[str] = []
    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        problems.append(f"Password must be at most {MAX_PASSWORD_BYTES} bytes long.")
    if not re.search(r"[A-Z]", password):
        problems.append("Password needs an uppercase letter.")
    if not re.search(r"[a-z]", password):
        problems.append("Password needs a lowercase letter.")
    if not re.search(r"\d", password):
        problems.append("Password needs a number.")
    if not re.search(r"[^A-Za-z0-9]", password):
        problems.append("Password needs a special character.")
    if re.search(r"\s", password):
        problems.append("Password must not contain spaces.")
    return problems
