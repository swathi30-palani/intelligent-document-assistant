"""PDF duplicate lookup tests."""

from src.auth.service import register_user
from src.database.dashboard_repository import add_document, get_document_by_hash


GOOD_PW = "Str0ng!Pass"


def test_document_hash_is_user_scoped(temp_db):
    first = register_user("First User", "firstdup@example.com", GOOD_PW, GOOD_PW)
    second = register_user("Second User", "seconddup@example.com", GOOD_PW, GOOD_PW)
    document_id = add_document(first.id, "notes.pdf", "data/uploads/1/notes.pdf", "abc123")

    assert get_document_by_hash(first.id, "abc123")["id"] == document_id
    assert get_document_by_hash(second.id, "abc123") is None
