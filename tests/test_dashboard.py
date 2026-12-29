"""Phase 3 dashboard persistence checks."""

from src.auth.service import register_user
from src.database.dashboard_repository import (
    add_document,
    count_conversations,
    count_documents,
    recent_conversations,
    recent_documents,
    get_chat_sessions,
)
from src.database.connection import get_connection
from src.database.user_repository import update_user_profile


GOOD_PW = "Str0ng!Pass"


def test_document_and_conversation_data_is_user_scoped(temp_db):
    first = register_user("First User", "first@example.com", GOOD_PW, GOOD_PW)
    second = register_user("Second User", "second@example.com", GOOD_PW, GOOD_PW)

    add_document(first.id, "first.txt", "data/uploads/first.txt")

    assert count_documents(first.id) == 1
    assert count_documents(second.id) == 0
    assert [item["filename"] for item in recent_documents(first.id)] == ["first.txt"]
    assert recent_documents(second.id) == []
    assert count_conversations(first.id) == 0
    assert recent_conversations(first.id) == []


def test_chat_totals_are_user_scoped(temp_db):
    first = register_user("First Chat", "chat1@example.com", GOOD_PW, GOOD_PW)
    second = register_user("Second Chat", "chat2@example.com", GOOD_PW, GOOD_PW)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (user_id, session_id, role, content) VALUES (?, ?, 'user', 'hello')",
            (first.id, "first-session"),
        )
        conn.execute(
            "INSERT INTO chat_history (user_id, session_id, role, content) VALUES (?, ?, 'user', 'hello')",
            (second.id, "second-session"),
        )

    assert count_conversations(first.id) == 1
    assert count_conversations(second.id) == 1
    assert len(recent_conversations(first.id)) == 1


def test_profile_update_persists(temp_db):
    user = register_user("Before Name", "before@example.com", GOOD_PW, GOOD_PW)

    updated = update_user_profile(user.id, "After Name", "after@example.com")

    assert updated.full_name == "After Name"
    assert updated.email == "after@example.com"


def test_chat_session_title_uses_first_question(temp_db):
    user = register_user("Title User", "title@example.com", GOOD_PW, GOOD_PW)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (user_id, session_id, role, content) "
            "VALUES (?, 'title-session', 'user', 'Questions about Verb Forms')",
            (user.id,),
        )

    sessions = get_chat_sessions(user.id)
    assert sessions[0]["title"] == "Questions about Verb Forms"
