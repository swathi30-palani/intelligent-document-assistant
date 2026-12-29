import sqlite3

import pytest

from src.auth.security import hash_password, verify_password
from src.auth.service import AuthError, authenticate_user, register_user

GOOD_PW = "Str0ng!Pass"


def _register(email="jane@example.com", name="Jane Doe", pw=GOOD_PW):
    return register_user(name, email, pw, pw)


def test_hash_is_bcrypt_salted_and_verifiable():
    h1, h2 = hash_password(GOOD_PW), hash_password(GOOD_PW)
    assert h1.startswith("$2") and h1 != h2  # unique salt each time
    assert GOOD_PW not in h1
    assert verify_password(GOOD_PW, h1)
    assert not verify_password("wrong", h1)
    assert not verify_password(GOOD_PW, "not-a-hash")


def test_registration_stores_only_hash(temp_db):
    user = _register()
    assert user.id and user.email == "jane@example.com"
    raw = sqlite3.connect(temp_db).execute("SELECT * FROM users").fetchall()
    assert len(raw) == 1
    assert GOOD_PW not in str(raw)
    assert raw[0][3].startswith("$2")


def test_duplicate_email_rejected_case_insensitively(temp_db):
    _register()
    with pytest.raises(AuthError, match="already exists"):
        _register(email="  JANE@Example.com ")


def test_registration_collects_all_errors(temp_db):
    with pytest.raises(AuthError) as exc:
        register_user("", "bad-email", "weak", "weak")
    assert len(exc.value.messages) >= 3


def test_password_mismatch(temp_db):
    with pytest.raises(AuthError, match="do not match"):
        register_user("Jane Doe", "jane@example.com", GOOD_PW, GOOD_PW + "x")


def test_login_success_and_case_insensitive_email(temp_db):
    _register()
    assert authenticate_user("JANE@example.com", GOOD_PW).email == "jane@example.com"


def test_login_errors_are_generic(temp_db):
    _register()
    with pytest.raises(AuthError) as wrong_pw:
        authenticate_user("jane@example.com", "Wrong!Pass1")
    with pytest.raises(AuthError) as no_user:
        authenticate_user("nobody@example.com", "Wrong!Pass1")
    assert wrong_pw.value.messages == no_user.value.messages == ["Invalid email or password."]


def test_lockout_after_repeated_failures(temp_db):
    _register()
    for _ in range(5):
        with pytest.raises(AuthError, match="Invalid"):
            authenticate_user("jane@example.com", "Wrong!Pass1")
    # even the correct password is refused while locked
    with pytest.raises(AuthError, match="Too many failed"):
        authenticate_user("jane@example.com", GOOD_PW)


def test_success_resets_failure_counter(temp_db):
    _register()
    for _ in range(4):
        with pytest.raises(AuthError):
            authenticate_user("jane@example.com", "Wrong!Pass1")
    authenticate_user("jane@example.com", GOOD_PW)
    for _ in range(4):
        with pytest.raises(AuthError, match="Invalid"):
            authenticate_user("jane@example.com", "Wrong!Pass1")
