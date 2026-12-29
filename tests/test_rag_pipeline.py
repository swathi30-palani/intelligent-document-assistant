import sys
import types

import src.evaluation as evaluation
import src.reranking as reranking


def test_reranking_is_sorted_and_preserves_metadata(monkeypatch):
    class FakeCrossEncoder:
        def __init__(self, model_name):
            self.model_name = model_name

        def predict(self, pairs):
            return [0.1, 0.9]

    sentence_transformers = __import__("sentence_transformers")
    monkeypatch.setattr(sentence_transformers, "CrossEncoder", FakeCrossEncoder)
    candidates = [
        {"document_id": 1, "chunk_id": "a", "text": "A", "document_name": "a.pdf"},
        {"document_id": 1, "chunk_id": "b", "text": "B", "document_name": "a.pdf"},
    ]
    results = reranking.rerank_candidates("query", candidates, top_n=2)
    assert [item["chunk_id"] for item in results] == ["b", "a"]
    assert [item["final_rank"] for item in results] == [1, 2]
    assert all("rerank_score" in item for item in results)


def test_evaluation_metrics_and_grounding():
    metrics = evaluation.retrieval_relevance(
        [
            {"document_id": 1, "chunk_id": "b"},
            {"document_id": 1, "chunk_id": "a"},
        ],
        {(1, "a")},
    )
    assert metrics["mrr"] == 0.5
    assert metrics["recall"] == 1.0
    citations = evaluation.citation_correctness(
        "Answer [Source 1]", [{"text": "context"}]
    )
    assert citations["citation_rate"] == 1.0


def test_ordinal_query_preserves_matching_experiment_chunk(monkeypatch):
    class FakeCrossEncoder:
        def __init__(self, model_name):
            pass

        def predict(self, pairs):
            return [0.9 if "last experiment" in pairs[index][1].lower() else 0.1 for index in range(len(pairs))]

    sentence_transformers = __import__("sentence_transformers")
    monkeypatch.setattr(sentence_transformers, "CrossEncoder", FakeCrossEncoder)
    candidates = [
        {
            "document_id": 1,
            "chunk_id": "p24",
            "text": "Last experiment instructions",
        },
        {
            "document_id": 1,
            "chunk_id": "p5",
            "text": "Ex. No: 2 HTTP WEB PROGRAM",
        },
    ]

    results = reranking.rerank_candidates("2nd experiment title", candidates, top_n=1)
    assert results[0]["chunk_id"] == "p5"
