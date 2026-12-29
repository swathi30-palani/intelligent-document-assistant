"""Phase 5 embedding and local Qdrant indexing tests."""

from types import SimpleNamespace

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

import src.vectorstore as vectorstore


def test_index_multiple_documents_metadata_isolation_and_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(
        vectorstore,
        "get_qdrant_config",
        lambda: SimpleNamespace(path=tmp_path / "qdrant", collection="test_chunks", dense_dim=3),
    )
    monkeypatch.setattr(vectorstore, "generate_embeddings", lambda texts: [[1.0, 0.0, 0.0] for _ in texts])

    client = QdrantClient(path=str(tmp_path / "qdrant"))
    chunks_a = [{"chunk_id": "a-1", "page_number": 2, "text": "first document"}]
    chunks_b = [{"chunk_id": "b-1", "page_number": 3, "text": "second document"}]

    assert vectorstore.index_document_chunks(
        client, user_id=1, document_id=10, document_name="a.pdf", chunks=chunks_a
    ) == 1
    assert vectorstore.index_document_chunks(
        client, user_id=2, document_id=20, document_name="b.pdf", chunks=chunks_b
    ) == 1
    client.close()

    reopened = QdrantClient(path=str(tmp_path / "qdrant"))
    user_one, _ = reopened.scroll(
        "test_chunks",
        scroll_filter=Filter(must=[FieldCondition(key="user_id", match=MatchValue(value=1))]),
        with_payload=True,
        limit=10,
    )
    assert len(user_one) == 1
    assert user_one[0].payload["document_name"] == "a.pdf"
    assert user_one[0].payload["page_number"] == 2
    assert user_one[0].payload["text"] == "first document"

    all_points, _ = reopened.scroll("test_chunks", with_payload=True, limit=10)
    assert {point.payload["document_id"] for point in all_points} == {10, 20}
    result = reopened.query_points(
        "test_chunks",
        query=[1.0, 0.0, 0.0],
        limit=2,
    )
    assert len(result.points) == 2
    reopened.close()


def test_empty_chunks_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(
        vectorstore,
        "get_qdrant_config",
        lambda: SimpleNamespace(path=tmp_path / "qdrant", collection="test_chunks", dense_dim=3),
    )
    monkeypatch.setattr(vectorstore, "generate_embeddings", lambda texts: [[1.0, 0.0, 0.0] for _ in texts])
    client = QdrantClient(path=str(tmp_path / "qdrant"))
    assert vectorstore.index_document_chunks(
        client,
        user_id=1,
        document_id=1,
        document_name="empty.pdf",
        chunks=[{"chunk_id": "1", "page_number": 1, "text": "   "}],
    ) == 0
    client.close()
