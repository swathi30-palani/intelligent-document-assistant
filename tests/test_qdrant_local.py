"""Qdrant persistent-local storage smoke test."""

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams


def test_qdrant_persistent_insert_search(tmp_path):
    storage = tmp_path / "qdrant"
    collection = "ida_test"

    client = QdrantClient(path=str(storage))
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=3, distance=Distance.COSINE),
    )
    client.upsert(
        collection_name=collection,
        points=[PointStruct(id=1, vector=[1.0, 0.0, 0.0], payload={"name": "test"})],
    )
    client.close()

    # A new client confirms the on-disk store and inserted point survive reopening.
    reopened = QdrantClient(path=str(storage))
    response = reopened.query_points(
        collection_name=collection,
        query=[1.0, 0.0, 0.0],
        limit=1,
    )
    reopened.close()

    assert response.points
    assert response.points[0].id == 1
