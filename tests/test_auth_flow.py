"""End-to-end UI tests using Streamlit's AppTest (no browser needed)."""

import time

import pytest
from streamlit.testing.v1 import AppTest

from conftest import ROOT

GOOD_PW = "Str0ng!Pass"


def new_app() -> AppTest:
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()


def register(at: AppTest, name="Jane Doe", email="jane@example.com", pw=GOOD_PW, confirm=None):
    at.text_input(key="reg_name").set_value(name)
    at.text_input(key="reg_email").set_value(email)
    at.text_input(key="reg_password").set_value(pw)
    at.text_input(key="reg_confirm").set_value(confirm or pw)
    at.button[1].click().run()  # second form button = "Create account"


def login(at: AppTest, email="jane@example.com", pw=GOOD_PW):
    at.text_input(key="login_email").set_value(email)
    at.text_input(key="login_password").set_value(pw)
    at.button[0].click().run()  # first form button = "Log in"


def logged_in_app() -> AppTest:
    at = new_app()
    register(at)
    login(at)
    return at


def test_logged_out_user_sees_only_login_page(temp_db):
    at = new_app()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["🔐 Log in", "📝 Register"]
    assert not at.title or "Welcome" not in at.title[0].value


def test_registration_success_then_duplicate(temp_db):
    at = new_app()
    register(at)
    assert any("Account created" in s.value for s in at.success)
    register(at)
    assert any("already exists" in e.value for e in at.error)


def test_registration_validation_messages(temp_db):
    at = new_app()
    register(at, name="J", email="nope", pw="weak", confirm="weak")
    messages = " ".join(e.value for e in at.error)
    assert "valid email" in messages and "at least 8" in messages and "at least 2" in messages


def test_login_wrong_password_stays_logged_out(temp_db):
    at = new_app()
    register(at)
    login(at, pw="Wrong!Pass1")
    assert any("Invalid email or password" in e.value for e in at.error)
    assert "auth" not in at.session_state


def test_login_success_shows_welcome_and_session(temp_db):
    at = logged_in_app()
    assert not at.exception
    assert "Welcome, Jane Doe" in at.title[0].value
    auth = at.session_state["auth"]
    assert len(auth["session_id"]) >= 40
    assert set(auth) == {"session_id", "user_id", "login_at", "last_active"}  # no secrets


def test_session_id_changes_on_each_login(temp_db):
    at = logged_in_app()
    first = at.session_state["auth"]["session_id"]
    at.button(key="logout_button").click().run()
    login(at)
    assert at.session_state["auth"]["session_id"] != first


def test_logout_clears_session_and_returns_to_login(temp_db):
    at = logged_in_app()
    at.button(key="logout_button").click().run()
    assert not at.exception
    assert "auth" not in at.session_state
    assert [t.label for t in at.tabs] == ["🔐 Log in", "📝 Register"]


def test_protected_page_blocked_without_login(temp_db):
    at = AppTest.from_file(str(ROOT / "views" / "welcome.py"), default_timeout=30).run()
    assert any("log in" in w.value.lower() for w in at.warning)
    assert not at.title  # nothing from the protected page rendered


def test_idle_session_expires(temp_db):
    at = logged_in_app()
    at.session_state["auth"]["last_active"] = time.time() - 31 * 60
    at.run()
    assert "auth" not in at.session_state
    assert any("expired" in i.value for i in at.info)


def test_active_session_survives_reruns(temp_db):
    at = logged_in_app()
    at.run()
    assert "Welcome, Jane Doe" in at.title[0].value


def test_deleted_account_ends_session(temp_db):
    import sqlite3

    at = logged_in_app()
    conn = sqlite3.connect(temp_db)
    conn.execute("DELETE FROM users")
    conn.commit()
    conn.close()
    at.run()
    assert "auth" not in at.session_state
