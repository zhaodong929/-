"""Knowledge-graph reasonableness metrics."""

from __future__ import annotations

import numpy as np


def concept_coverage_at_k(rankings: dict[str, list[str]], history_concepts: dict[str, set[str]], course_concepts: dict[str, set[str]], k: int = 10) -> float:
    """Soft concept overlap coverage for recommended courses."""
    scores = []
    for user_id, ranked in rankings.items():
        known = history_concepts.get(user_id, set())
        for course_id in ranked[:k]:
            concepts = course_concepts.get(course_id, set())
            if concepts:
                scores.append(len(known & concepts) / len(concepts))
    return float(np.mean(scores)) if scores else 0.0
