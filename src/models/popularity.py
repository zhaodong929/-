"""Popularity baseline recommender."""

from __future__ import annotations

import pandas as pd


class PopularityRecommender:
    """Rank courses by training interaction count."""

    def __init__(self) -> None:
        self.ranking: list[str] = []
        self.scores: dict[str, float] = {}
        self.seen: dict[str, set[str]] = {}

    def fit(self, train: pd.DataFrame, course_ids: list[str] | None = None) -> "PopularityRecommender":
        """Fit popularity counts and train-history exclusion sets."""
        counts = train["course_id"].astype(str).value_counts()
        all_ids = list(course_ids or counts.index.astype(str))
        self.scores = {course_id: float(counts.get(course_id, 0)) for course_id in all_ids}
        self.ranking = sorted(all_ids, key=lambda course_id: (-self.scores[course_id], course_id))
        self.seen = {str(user): set(group["course_id"].astype(str)) for user, group in train.groupby("student_id")}
        return self

    def recommend(self, student_id: str, top_k: int = 10, exclude_seen: bool = True) -> list[tuple[str, float]]:
        """Return unseen popular courses."""
        seen = self.seen.get(str(student_id), set()) if exclude_seen else set()
        rows = [(course_id, self.scores.get(course_id, 0.0)) for course_id in self.ranking if course_id not in seen]
        return rows[:top_k]
