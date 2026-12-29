"""Phase 6 semantic search tests."""

from types import SimpleNamespace

from qdrant_client import QdrantClient

import src.vectorstore as vectorstore


def local_config(tmp_path):
    return SimpleNamespace(path=tmp_path / "qdrant", collection="test_chunks", dense_dim=3)


def test_semantic_search_top_k_metadata_and_user_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(vectorstore, "get_qdrant_config", lambda: local_config(tmp_path))
    monkeypatch.setattr(
        vectorstore,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0, 0.0] for _ in texts],
    )
    client = QdrantClient(path=str(tmp_path / "qdrant"))
    vectorstore.index_document_chunks(
        client,
        user_id=1,
        document_id=10,
        document_name="owned.pdf",
        chunks=[
            {"chunk_id": "one", "page_number": 2, "text": "owned text"},
            {"chunk_id": "two", "page_number": 3, "text": "more owned text"},
        ],
    )
    vectorstore.index_document_chunks(
        client,
        user_id=2,
        document_id=20,
        document_name="other.pdf",
        chunks=[{"chunk_id": "other", "page_number": 9, "text": "private text"}],
    )

    results = vectorstore.semantic_search(client, "find owned", user_id=1, top_k=5)
    assert len(results) == 2
    assert all(result["document_name"] == "owned.pdf" for result in results)
    assert {result["page_number"] for result in results} == {2, 3}
    assert results == sorted(results, key=lambda item: item["score"], reverse=True)
    client.close()


def test_semantic_search_empty_query(tmp_path, monkeypatch):
    monkeypatch.setattr(vectorstore, "get_qdrant_config", lambda: local_config(tmp_path))
    client = QdrantClient(path=str(tmp_path / "qdrant"))
    try:
        vectorstore.semantic_search(client, "   ", user_id=1)
    except ValueError as exc:
        assert "empty" in str(exc)
    else:
        raise AssertionError("empty query should fail")
    client.close()


def test_semantic_search_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(vectorstore, "get_qdrant_config", lambda: local_config(tmp_path))
    monkeypatch.setattr(
        vectorstore,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0, 0.0] for _ in texts],
    )
    first = QdrantClient(path=str(tmp_path / "qdrant"))
    vectorstore.index_document_chunks(
        first,
        user_id=1,
        document_id=30,
        document_name="persist.pdf",
        chunks=[{"chunk_id": "persist", "page_number": 4, "text": "persistent text"}],
    )
    first.close()

    reopened = QdrantClient(path=str(tmp_path / "qdrant"))
    results = vectorstore.semantic_search(reopened, "persistent", user_id=1, top_k=5)
    assert results and results[0]["page_number"] == 4
    reopened.close()
