"""Hugging Face model configuration (dense embeddings, sparse model, re-ranker)."""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import get_settings, is_placeholder


@dataclass(frozen=True)
class HuggingFaceConfig:
    token: str
    embedding_model: str
    embedding_dim: int
    sparse_model: str
    reranker_model: str

    @property
    def has_token(self) -> bool:
        return not is_placeholder(self.token)


def get_huggingface_config() -> HuggingFaceConfig:
    s = get_settings()
    return HuggingFaceConfig(
        token=s.hf_token,
        embedding_model=s.hf_embedding_model,
        embedding_dim=s.hf_embedding_dim,
        sparse_model=s.hf_sparse_model,
        reranker_model=s.hf_reranker_model,
    )
