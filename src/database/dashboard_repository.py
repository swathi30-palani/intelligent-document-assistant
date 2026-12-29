"""User-scoped document and chat metadata queries for the dashboard."""

from __future__ import annotations

from pathlib import Path

from config import get_qdrant_config
from src.database.connection import get_connection


def count_documents(user_id: int) -> int:
    with get_connection() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) FROM documents WHERE user_id = ?", (user_id,)
            ).fetchone()[0]
        )


def count_conversations(user_id: int) -> int:
    with get_connection() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(DISTINCT session_id) FROM chat_history WHERE user_id = ?",
                (user_id,),
            ).fetchone()[0]
        )


def recent_documents(user_id: int, limit: int = 5) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, file_path, file_hash, num_chunks, uploaded_at
            FROM documents
            WHERE user_id = ?
            ORDER BY uploaded_at DESC, id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def recent_conversations(user_id: int, limit: int = 5) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT session_id,
                   MAX(created_at) AS updated_at,
                   COUNT(*) AS message_count
            FROM chat_history
            WHERE user_id = ?
            GROUP BY session_id
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def add_document(
    user_id: int,
    filename: str,
    file_path: str | Path,
    file_hash: str | None = None,
) -> int:
    """Store document metadata and optionally its processed chunk count."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (user_id, filename, file_path, file_hash)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, filename, str(file_path), file_hash),
        )
        return int(cursor.lastrowid)


def get_document_by_hash(user_id: int, file_hash: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, filename, file_path, file_hash, num_chunks, uploaded_at
            FROM documents
            WHERE user_id = ? AND file_hash = ?
            ORDER BY id DESC LIMIT 1
            """,
            (user_id, file_hash),
        ).fetchone()
    return dict(row) if row else None


def update_document_chunk_count(document_id: int, user_id: int, num_chunks: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE documents SET num_chunks = ? WHERE id = ? AND user_id = ?",
            (num_chunks, document_id, user_id),
        )


def store_document_chunks(chunks: list[dict], user_id: int) -> None:
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO document_chunks
                (document_id, user_id, document_name, page_number, chunk_id, chunk_index, text)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    chunk["document_id"],
                    user_id,
                    chunk["document_name"],
                    chunk["page_number"],
                    chunk["chunk_id"],
                    chunk["chunk_index"],
                    chunk["text"],
                )
                for chunk in chunks
            ],
        )


def get_document_chunks(document_id: int, user_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT chunk_id, chunk_index, page_number, document_name, text
            FROM document_chunks
            WHERE document_id = ? AND user_id = ?
            ORDER BY chunk_index
            """,
            (document_id, user_id),
        ).fetchall()
    return [dict(row) for row in rows]


def get_user_document_chunks(user_id: int) -> list[dict]:
    """Return all extracted chunks belonging to one authenticated user."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT document_id, chunk_id, chunk_index, page_number,
                   document_name, text
            FROM document_chunks
            WHERE user_id = ?
            ORDER BY document_id, chunk_index
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def store_chat_message(user_id: int, session_id: str, role: str, content: str) -> None:
    if role not in ("user", "assistant"):
        raise ValueError("role must be 'user' or 'assistant'")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_history (user_id, session_id, role, content)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, session_id, role, content),
        )


def get_chat_sessions(user_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT ch.session_id,
                   MIN(ch.created_at) AS created_at,
                   MAX(ch.created_at) AS updated_at,
                   COUNT(*) AS message_count,
                   (
                       SELECT content FROM chat_history first
                       WHERE first.session_id = ch.session_id
                         AND first.user_id = ch.user_id
                         AND first.role = 'user'
                       ORDER BY first.id LIMIT 1
                   ) AS first_question
            FROM chat_history ch
            WHERE ch.user_id = ?
            GROUP BY ch.session_id, ch.user_id
            ORDER BY updated_at DESC
            """,
            (user_id,),
        ).fetchall()
    sessions = [dict(row) for row in rows]
    for session in sessions:
        question = (session.get("first_question") or "").strip()
        if question:
            title = " ".join(question.split())
            session["title"] = title if len(title) <= 55 else title[:52].rstrip() + "..."
        else:
            session["title"] = "New conversation"
    return sessions


def get_chat_messages(user_id: int, session_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content, created_at
            FROM chat_history
            WHERE user_id = ? AND session_id = ?
            ORDER BY id
            """,
            (user_id, session_id),
        ).fetchall()
    return [dict(row) for row in rows]


def delete_chat_session(user_id: int, session_id: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM chat_history WHERE user_id = ? AND session_id = ?",
            (user_id, session_id),
        )


def delete_document(user_id: int, document_id: int) -> bool:
    """Delete one user's document metadata/chunks and its uploaded file."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT file_path FROM documents WHERE id = ? AND user_id = ?",
            (document_id, user_id),
        ).fetchone()
        if not row:
            return False
        conn.execute(
            "DELETE FROM documents WHERE id = ? AND user_id = ?",
            (document_id, user_id),
        )

    try:
        Path(row["file_path"]).unlink(missing_ok=True)
    except OSError:
        pass

    try:
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        from src.vectorstore import get_qdrant_client

        client = get_qdrant_client()
        try:
            client.delete(
                collection_name=get_qdrant_config().collection,
                points_selector=Filter(
                    must=[
                        FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                        FieldCondition(key="document_id", match=MatchValue(value=document_id)),
                    ]
                ),
            )
        finally:
            client.close()
    except Exception:
        pass
    return True
