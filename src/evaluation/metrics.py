"""Top-K recommendation metrics."""

from __future__ import annotations

from itertools import combinations

import numpy as np


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """Precision among first K predictions."""
    return len(set(ranked[:k]) & relevant) / max(1, k)


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """Recall of relevant holdouts among first K predictions."""
    return len(set(ranked[:k]) & relevant) / max(1, len(relevant))


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """Binary NDCG at K."""
    gains = [1.0 / np.log2(index + 2) for index, item in enumerate(ranked[:k]) if item in relevant]
    ideal = sum(1.0 / np.log2(index + 2) for index in range(min(k, len(relevant))))
    return float(sum(gains) / ideal) if ideal else 0.0


def mrr_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """Reciprocal rank of first hit at K."""
    for index, item in enumerate(ranked[:k]):
        if item in relevant:
            return 1.0 / (index + 1)
    return 0.0


def hitrate_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """Whether any relevant item appears at K."""
    return float(bool(set(ranked[:k]) & relevant))


def coverage_at_k(rankings: dict[str, list[str]], catalog: set[str], k: int) -> float:
    """Fraction of catalog items ever recommended."""
    recommended = {item for ranked in rankings.values() for item in ranked[:k]}
    return len(recommended) / max(1, len(catalog))


def ild_diversity_at_k(rankings: dict[str, list[str]], item_vectors: dict[str, np.ndarray], k: int) -> float:
    """Mean intra-list cosine distance."""
    values = []
    for ranked in rankings.values():
        vectors = [item_vectors[item] for item in ranked[:k] if item in item_vectors]
        if len(vectors) < 2:
            continue
        for left, right in combinations(vectors, 2):
            denom = np.linalg.norm(left) * np.linalg.norm(right)
            values.append(1.0 - float(left @ right / denom) if denom else 0.0)
    return float(np.mean(values)) if values else 0.0
