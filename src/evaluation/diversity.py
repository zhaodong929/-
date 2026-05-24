"""Category and embedding diversity helpers."""

from __future__ import annotations

import numpy as np


def categorical_vectors(item_to_category: dict[str, str]) -> dict[str, np.ndarray]:
    """One-hot encode categories for ILD fallback."""
    categories = sorted(set(item_to_category.values()))
    index = {category: offset for offset, category in enumerate(categories)}
    vectors = {}
    for item, category in item_to_category.items():
        vector = np.zeros(len(categories), dtype=np.float32)
        vector[index[category]] = 1.0
        vectors[item] = vector
    return vectors
