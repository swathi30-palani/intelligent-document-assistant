from src.retrieval import bm25_search, reciprocal_rank_fusion


def test_bm25_search_user_scoped_and_ranked():
    chunks = [
        {"document_id": 1, "chunk_id": "1", "text": "invoice amount due"},
        {"document_id": 1, "chunk_id": "2", "text": "unrelated contract text"},
    ]
    results = bm25_search("invoice", chunks, top_k=5)
    assert results and results[0]["chunk_id"] == "1"
    assert results[0]["bm25_score"] > 0


def test_rrf_deduplicates_and_fuses_rankings():
    dense = [{"document_id": 1, "chunk_id": "a", "score": 0.9, "text": "A"}]
    bm25 = [
        {"document_id": 1, "chunk_id": "a", "bm25_score": 2.0, "text": "A"},
        {"document_id": 1, "chunk_id": "b", "bm25_score": 1.0, "text": "B"},
    ]
    results = reciprocal_rank_fusion(dense, bm25, rrf_constant=60, top_k=5)
    assert len(results) == 2
    assert results[0]["chunk_id"] == "a"
    assert results[0]["rrf_score"] > results[1]["rrf_score"]


def test_bm25_matches_conservative_term_prefixes():
    chunks = [
        {"document_id": 1, "chunk_id": "a", "text": "The pharmacy calculates inventory totals"},
        {"document_id": 1, "chunk_id": "b", "text": "Unrelated weather forecast"},
    ]

    results = bm25_search("pharmacist", chunks, top_k=5)
    assert results
    assert results[0]["chunk_id"] == "a"
