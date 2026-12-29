"""Lightweight retrieval and answer-quality evaluation helpers."""

from __future__ import annotations

import time


def retrieval_relevance(results: list[dict], relevant_chunk_keys: set[tuple]) -> dict:
    retrieved = [
        (item.get("document_id"), item.get("chunk_id"))
        for item in results
    ]
    relevant_retrieved = [key for key in retrieved if key in relevant_chunk_keys]
    precision = len(relevant_retrieved) / len(retrieved) if retrieved else 0.0
    recall = (
        len(set(relevant_retrieved) & relevant_chunk_keys) / len(relevant_chunk_keys)
        if relevant_chunk_keys
        else 0.0
    )
    reciprocal_rank = next(
        (
            1.0 / (index + 1)
            for index, key in enumerate(retrieved)
            if key in relevant_chunk_keys
        ),
        0.0,
    )
    return {
        "precision": precision,
        "recall": recall,
        "mrr": reciprocal_rank,
        "retrieved": len(retrieved),
    }


def citation_correctness(answer: str, sources: list[dict]) -> dict:
    cited_sources = sum(
        1
        for index in range(1, len(sources) + 1)
        if f"[Source {index}]" in answer
    )
    return {
        "source_count": len(sources),
        "cited_source_count": cited_sources,
        "citation_rate": cited_sources / len(sources) if sources else 0.0,
    }


def answer_grounding(answer: str, sources: list[dict]) -> dict:
    """Heuristic grounding check: report overlap with retrieved source text."""
    answer_tokens = {token.lower() for token in answer.split() if len(token) > 3}
    source_tokens = set()
    for source in sources:
        source_tokens.update(
            token.lower()
            for token in str(source.get("text", "")).split()
            if len(token) > 3
        )
    overlap = answer_tokens & source_tokens
    rate = len(overlap) / len(answer_tokens) if answer_tokens else 0.0
    return {"grounding_overlap": rate, "overlap_tokens": len(overlap)}


def timed_call(function, *args, **kwargs):
    started = time.perf_counter()
    value = function(*args, **kwargs)
    return value, time.perf_counter() - started
