"""Qdrant persistent-local client helpers."""

from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    Filter,
    FieldCondition,
    MatchAny,
    MatchValue,
    PointStruct,
    VectorParams,
)

from config import get_huggingface_config, get_qdrant_config


def get_qdrant_client() -> QdrantClient:
    """Open Qdrant in persistent local-storage mode."""
    cfg = get_qdrant_config()
    cfg.path.mkdir(parents=True, exist_ok=True)
    return QdrantClient(path=str(cfg.path))


class EmbeddingError(RuntimeError):
    """Raised when embeddings cannot be generated."""


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate dense embeddings using the configured Hugging Face model."""
    texts = [text.strip() for text in texts if text and text.strip()]
    if not texts:
        return []
    try:
        from sentence_transformers import SentenceTransformer

        cfg = get_huggingface_config()
        model = SentenceTransformer(cfg.embedding_model)
        vectors = model.encode(texts, normalize_embeddings=True).tolist()
    except Exception as exc:
        raise EmbeddingError(f"Embedding generation failed: {exc}") from exc

    expected = get_huggingface_config().embedding_dim
    if any(len(vector) != expected for vector in vectors):
        raise EmbeddingError(
            f"Embedding dimension mismatch: expected {expected}, got "
            f"{sorted({len(vector) for vector in vectors})}"
        )
    return vectors


def ensure_collection(client: QdrantClient, collection_name: str | None = None) -> str:
    cfg = get_qdrant_config()
    name = collection_name or cfg.collection
    if not client.collection_exists(name):
        client.create_collection(
            name,
            vectors_config=VectorParams(size=cfg.dense_dim, distance=Distance.COSINE),
        )
    else:
        info = client.get_collection(name)
        vector_size = info.config.params.vectors.size
        if vector_size != cfg.dense_dim:
            raise EmbeddingError(
                f"Qdrant collection dimension mismatch: expected {cfg.dense_dim}, "
                f"got {vector_size}"
            )
    return name


def index_document_chunks(
    client: QdrantClient,
    *,
    user_id: int,
    document_id: int,
    document_name: str,
    chunks: list[dict],
) -> int:
    """Embed and upsert one document, avoiding duplicate chunk IDs."""
    usable = [chunk for chunk in chunks if str(chunk.get("text", "")).strip()]
    if not usable:
        return 0

    vectors = generate_embeddings([str(chunk["text"]).strip() for chunk in usable])
    name = ensure_collection(client)
    points = []
    for chunk, vector in zip(usable, vectors):
        stable_id = f"{user_id}:{document_id}:{chunk['chunk_id']}"
        # UUID-free deterministic integer IDs are needed for repeatable upserts.
        import hashlib

        numeric_id = int(hashlib.sha256(stable_id.encode("utf-8")).hexdigest()[:15], 16)
        points.append(
            PointStruct(
                id=numeric_id,
                vector=vector,
                payload={
                    "user_id": user_id,
                    "document_id": document_id,
                    "document_name": document_name,
                    "chunk_id": chunk["chunk_id"],
                    "page_number": chunk["page_number"],
                    "text": str(chunk["text"]).strip(),
                },
            )
        )
    client.upsert(collection_name=name, points=points)
    return len(points)


def document_is_indexed(client: QdrantClient, user_id: int, document_id: int) -> bool:
    name = ensure_collection(client)
    response = client.scroll(
        collection_name=name,
        scroll_filter=Filter(
            must=[
                FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                FieldCondition(key="document_id", match=MatchValue(value=document_id)),
            ]
        ),
        limit=1,
        with_payload=False,
        with_vectors=False,
    )
    return bool(response[0])


def semantic_search(
    client: QdrantClient,
    query: str,
    user_id: int,
    top_k: int = 5,
    document_ids: list[int] | None = None,
) -> list[dict]:
    """Search dense document chunks for one authenticated user."""
    query = (query or "").strip()
    if not query:
        raise ValueError("Search query cannot be empty.")
    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    query_vectors = generate_embeddings([query])
    if not query_vectors:
        raise EmbeddingError("The query produced no embedding.")

    name = get_qdrant_config().collection
    if not client.collection_exists(name):
        return []
    name = ensure_collection(client, name)
    filter_conditions = [
        FieldCondition(key="user_id", match=MatchValue(value=user_id))
    ]
    if document_ids:
        filter_conditions.append(
            FieldCondition(
                key="document_id",
                match=MatchAny(any=[int(document_id) for document_id in document_ids]),
            )
        )
    response = client.query_points(
        collection_name=name,
        query=query_vectors[0],
        query_filter=Filter(must=filter_conditions),
        limit=max(top_k * 3, top_k),
        with_payload=True,
    )

    results = []
    seen_chunks = set()
    for point in response.points:
        payload = point.payload or {}
        chunk_id = str(payload.get("chunk_id", "")).strip()
        dedupe_key = (payload.get("document_id"), chunk_id)
        if dedupe_key in seen_chunks:
            continue
        seen_chunks.add(dedupe_key)
        results.append(
            {
                "chunk_id": chunk_id,
                "document_id": payload.get("document_id"),
                "document_name": payload.get("document_name", "Unknown document"),
                "page_number": payload.get("page_number"),
                "text": payload.get("text", ""),
                "score": float(point.score),
            }
        )
        if len(results) >= top_k:
            break
    return results
