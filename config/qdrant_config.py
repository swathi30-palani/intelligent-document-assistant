"""Qdrant persistent-local configuration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import PROJECT_ROOT, get_settings

# Named vectors used for hybrid search (dense + sparse) in later phases.
DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "sparse"


@dataclass(frozen=True)
class QdrantConfig:
    path: Path
    collection: str
    dense_dim: int

    @property
    def is_configured(self) -> bool:
        return bool(self.collection) and self.dense_dim > 0


def get_qdrant_config() -> QdrantConfig:
    s = get_settings()
    raw_path = Path(s.qdrant_path)
    path = raw_path if raw_path.is_absolute() else PROJECT_ROOT / raw_path
    return QdrantConfig(
        path=path,
        collection=s.qdrant_collection,
        dense_dim=s.hf_embedding_dim,
    )
