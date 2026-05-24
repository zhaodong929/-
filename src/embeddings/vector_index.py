"""Vector index wrappers for semantic recall."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.embeddings.encoder import l2_normalize
from src.utils.io import dump_pickle, load_pickle


class VectorIndex:
    """Use FAISS, sklearn neighbors, or brute-force cosine lookup."""

    def __init__(self, ids: list[str], vectors: np.ndarray) -> None:
        self.ids = [str(item) for item in ids]
        self.vectors = l2_normalize(np.asarray(vectors, dtype=np.float32))
        self.backend = "bruteforce"
        self.index = None

    def build(self) -> "VectorIndex":
        """Build the best available index."""
        try:
            import faiss

            index = faiss.IndexFlatIP(self.vectors.shape[1])
            index.add(self.vectors)
            self.index = index
            self.backend = "faiss"
            return self
        except Exception:
            pass
        try:
            from sklearn.neighbors import NearestNeighbors

            index = NearestNeighbors(metric="cosine")
            index.fit(self.vectors)
            self.index = index
            self.backend = "sklearn_nearest_neighbors"
        except Exception:
            self.backend = "bruteforce"
        return self

    def search(self, queries: np.ndarray, top_n: int = 10) -> list[list[tuple[str, float]]]:
        """Return ranked ids and cosine-like scores."""
        queries = l2_normalize(np.asarray(queries, dtype=np.float32))
        top_n = min(top_n, len(self.ids))
        if self.backend == "faiss" and self.index is not None:
            scores, indices = self.index.search(queries, top_n)
        elif self.backend == "sklearn_nearest_neighbors" and self.index is not None:
            distances, indices = self.index.kneighbors(queries, n_neighbors=top_n)
            scores = 1.0 - distances
        else:
            all_scores = queries @ self.vectors.T
            indices = np.argsort(-all_scores, axis=1)[:, :top_n]
            scores = np.take_along_axis(all_scores, indices, axis=1)
        return [[(self.ids[int(index)], float(score)) for index, score in zip(row_indices, row_scores)] for row_indices, row_scores in zip(indices, scores)]

    def save(self, path: str | Path) -> None:
        """Persist brute-force-safe vectors and id map."""
        dump_pickle({"ids": self.ids, "vectors": self.vectors}, path)

    @classmethod
    def load(cls, path: str | Path) -> "VectorIndex":
        """Load and rebuild the best local backend."""
        payload = load_pickle(path)
        return cls(payload["ids"], payload["vectors"]).build()
