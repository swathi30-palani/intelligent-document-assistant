"""Hybrid (dense + sparse) retrieval (Phase 3)."""

from __future__ import annotations

import math
import re
from collections import Counter


class BM25IndexUnavailableError(RuntimeError):
    """Raised when an on-disk/document chunk BM25 index cannot be built."""


def _tokens(text: str) -> list[str]:
    normalized = re.sub(
        r"\b([0-9]+)(?:st|nd|rd|th)\b",
        r"\1",
        (text or "").lower(),
    )
    return re.findall(r"[A-Za-z0-9]+", normalized)


def _matching_frequency(document: list[str], term: str) -> int:
    """Count exact matches and conservative prefixes for inflected/related terms."""
    if len(term) < 4:
        return sum(token == term for token in document)
    frequency = 0
    for token in document:
        if token == term:
            frequency += 1
            continue
        if len(token) < 4:
            continue
        prefix_length = 0
        for left, right in zip(term, token):
            if left != right:
                break
            prefix_length += 1
        shorter = min(len(term), len(token))
        if prefix_length >= 5 and prefix_length / shorter >= 0.65:
            frequency += 1
    return frequency


def _document_matches(document: list[str], term: str) -> bool:
    return _matching_frequency(document, term) > 0


def bm25_search(
    query: str,
    chunks: list[dict],
    user_id: int | None = None,
    top_k: int = 5,
) -> list[dict]:
    """Rank user-scoped document chunks with an in-memory Okapi BM25 index."""
    query = (query or "").strip()
    if not query:
        raise ValueError("Search query cannot be empty.")
    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    try:
        scoped = [
            chunk
            for chunk in chunks
            if user_id is None or chunk.get("user_id") is None or chunk["user_id"] == user_id
        ]
        if not scoped:
            return []

        documents = [_tokens(str(chunk.get("text", ""))) for chunk in scoped]
        if not any(documents):
            return []

        average_length = sum(len(document) for document in documents) / len(documents)
        query_terms = _tokens(query)
        if not query_terms:
            return []
        k1 = 1.5
        b = 0.75
        scored = []
        for index, (chunk, document) in enumerate(zip(scoped, documents)):
            score = 0.0
            length_normalizer = k1 * (1 - b + b * len(document) / (average_length or 1))
            for term in set(query_terms):
                frequency = _matching_frequency(document, term)
                if not frequency:
                    continue
                df = sum(
                    1
                    for candidate_document in documents
                    if _document_matches(candidate_document, term)
                )
                idf = math.log(1 + (len(documents) - df + 0.5) / (df + 0.5))
                score += idf * (
                    frequency * (k1 + 1) / (frequency + length_normalizer)
                )
            if score > 0:
                result = dict(chunk)
                result["bm25_score"] = float(score)
                scored.append(result)

        scored.sort(key=lambda item: item["bm25_score"], reverse=True)
        return scored[:top_k]
    except BM25IndexUnavailableError:
        raise
    except Exception as exc:
        raise BM25IndexUnavailableError(f"BM25 index unavailable: {exc}") from exc


def _chunk_key(result: dict) -> tuple:
    return (result.get("document_id"), str(result.get("chunk_id", "")))


def reciprocal_rank_fusion(
    dense_results: list[dict],
    bm25_results: list[dict],
    rrf_constant: float = 60.0,
    top_k: int | None = None,
) -> list[dict]:
    """Fuse independently ranked lists and remove duplicate chunks."""
    if rrf_constant <= 0:
        raise ValueError("rrf_constant must be positive.")

    fused: dict[tuple, dict] = {}
    ranks = ((dense_results, "dense"), (bm25_results, "bm25"))
    for results, source in ranks:
        for rank, result in enumerate(results, start=1):
            key = _chunk_key(result)
            if key not in fused:
                fused[key] = dict(result)
                fused[key]["rrf_score"] = 0.0
            fused[key]["rrf_score"] += 1.0 / (rrf_constant + rank)
            if source == "dense" and "dense_score" not in fused[key]:
                fused[key]["dense_score"] = result.get("score")
            if source == "bm25" and "bm25_score" not in fused[key]:
                fused[key]["bm25_score"] = result.get("bm25_score")

    combined = list(fused.values())
    combined.sort(key=lambda item: item["rrf_score"], reverse=True)
    return combined[:top_k] if top_k is not None else combined


__all__ = [
    "BM25IndexUnavailableError",
    "bm25_search",
    "reciprocal_rank_fusion",
]
