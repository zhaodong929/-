"""Reproducible unseen-course negative sampling."""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

import numpy as np
import pandas as pd


class NegativeSampler:
    """Sample unseen course ids for each student."""

    def __init__(self, interactions: pd.DataFrame, course_ids: Iterable[str], seed: int = 2026, all_positive: pd.DataFrame | None = None) -> None:
        self.rng = np.random.default_rng(seed)
        self.course_ids = np.array(sorted({str(item) for item in course_ids}))
        self.seen: dict[str, set[str]] = defaultdict(set)
        positive_frame = all_positive if all_positive is not None else interactions
        for row in positive_frame.itertuples(index=False):
            self.seen[str(row.student_id)].add(str(row.course_id))

    def sample(self, student_id: str, n: int = 1) -> list[str]:
        """Sample up to n unseen course ids for a student."""
        candidates = [course for course in self.course_ids if course not in self.seen.get(str(student_id), set())]
        if not candidates:
            return []
        size = min(n, len(candidates))
        return self.rng.choice(candidates, size=size, replace=False).tolist()

    def training_negatives(self, positives: pd.DataFrame, n: int = 1) -> pd.DataFrame:
        """Return one or more labeled negatives for positive interaction rows."""
        rows = []
        for row in positives.itertuples(index=False):
            for course_id in self.sample(str(row.student_id), n):
                rows.append({"student_id": str(row.student_id), "course_id": course_id, "label": 0})
        return pd.DataFrame(rows)

    def evaluation_candidates(self, test: pd.DataFrame, negatives_per_user: int = 99) -> dict[str, list[str]]:
        """Return holdout plus sampled negatives per student."""
        candidates = {}
        for student_id, group in test.groupby("student_id"):
            positives = group["course_id"].astype(str).tolist()
            candidates[str(student_id)] = positives + self.sample(str(student_id), negatives_per_user)
        return candidates
