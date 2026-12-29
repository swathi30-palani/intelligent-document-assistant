"""Cross-encoder re-ranking (Phase 4)."""

from __future__ import annotations

import re

from config import get_huggingface_config


class RerankingError(RuntimeError):
    """Raised when cross-encoder loading or inference fails."""


def rerank_candidates(query: str, candidates: list[dict], top_n: int = 5) -> list[dict]:
    """Rerank chunks with the configured Sentence Transformers cross-encoder."""
    query = (query or "").strip()
    if not query:
        raise ValueError("Search query cannot be empty.")
    if top_n <= 0:
        raise ValueError("top_n must be positive.")
    if not candidates:
        return []

    try:
        from sentence_transformers import CrossEncoder

        model_name = get_huggingface_config().reranker_model
        model = CrossEncoder(model_name)
        pairs = [(query, str(candidate.get("text", ""))) for candidate in candidates]
        scores = model.predict(pairs)
    except Exception as exc:
        raise RerankingError(f"Cross-encoder reranking failed: {exc}") from exc

    reranked = []
    for retrieval_rank, (candidate, score) in enumerate(zip(candidates, scores), start=1):
        item = dict(candidate)
        item["retrieval_rank"] = int(candidate.get("retrieval_rank", retrieval_rank))
        item["rerank_score"] = float(score)
        reranked.append(item)
    reranked.sort(key=lambda item: item["rerank_score"], reverse=True)
    selected = reranked[:top_n]

    ordinal_match = re.search(r"\b([0-9]+)(?:st|nd|rd|th)\b", query.lower())
    if ordinal_match:
        ordinal = ordinal_match.group(1)
        ordinal_pattern = re.compile(
            rf"\bex\.?\s*(?:no\.?|number)?\s*[:\-]?\s*{re.escape(ordinal)}\b",
            re.IGNORECASE,
        )
        lexical_matches = [
            item
            for item in reranked
            if ordinal_pattern.search(str(item.get("text", "")))
        ]
        selected_keys = {
            (item.get("document_id"), item.get("chunk_id")) for item in selected
        }
        for item in lexical_matches:
            key = (item.get("document_id"), item.get("chunk_id"))
            if key not in selected_keys:
                selected = selected[:-1] + [item]
                selected_keys.add(key)
                break

    for final_rank, item in enumerate(selected, start=1):
        item["final_rank"] = final_rank
    return selected


__all__ = ["RerankingError", "rerank_candidates"]
