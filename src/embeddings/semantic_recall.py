"""Semantic profile-to-course recall."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.embeddings.encoder import SemanticEncoder
from src.embeddings.vector_index import VectorIndex


class SemanticRecall:
    """Encode profile text and retrieve semantically close courses."""

    def __init__(self, encoder: SemanticEncoder, index: VectorIndex) -> None:
        self.encoder = encoder
        self.index = index

    @classmethod
    def from_artifacts(cls, artifact_dir: str | Path) -> "SemanticRecall":
        """Load built encoder/index artifacts."""
        target = Path(artifact_dir)
        return cls(SemanticEncoder.load(target), VectorIndex.load(target / "semantic_index.pkl"))

    def recall(self, profile_text: str, top_n: int = 30) -> list[tuple[str, float]]:
        """Return semantic course candidates."""
        return self.index.search(self.encoder.transform([profile_text]), top_n)[0]


def semantic_scores(query_vector: np.ndarray, ids: list[str], vectors: np.ndarray) -> dict[str, float]:
    """Return dense semantic cosine scores keyed by course."""
    values = vectors @ query_vector.reshape(-1)
    return {str(course_id): float(score) for course_id, score in zip(ids, values)}
