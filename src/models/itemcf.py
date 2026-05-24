"""Item-based collaborative filtering baseline."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd
from scipy import sparse


class ItemCFRecommender:
    """Item-item similarity recommender using user co-enrollment."""

    def __init__(self, metric: str = "cosine") -> None:
        if metric not in {"cosine", "jaccard"}:
            raise ValueError("metric must be cosine or jaccard")
        self.metric = metric
        self.item_ids: list[str] = []
        self.item_index: dict[str, int] = {}
        self.similarity: np.ndarray | None = None
        self.user_history: dict[str, set[str]] = {}

    def fit(self, train: pd.DataFrame, course_ids: list[str] | None = None) -> "ItemCFRecommender":
        """Build a binary interaction matrix and dense item similarities."""
        users = sorted(train["student_id"].astype(str).unique())
        self.item_ids = sorted(set(course_ids or train["course_id"].astype(str)))
        user_index = {user: index for index, user in enumerate(users)}
        self.item_index = {item: index for index, item in enumerate(self.item_ids)}
        rows = [user_index[str(user)] for user in train["student_id"]]
        cols = [self.item_index[str(item)] for item in train["course_id"]]
        matrix = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(users), len(self.item_ids)))
        if self.metric == "cosine":
            co = (matrix.T @ matrix).toarray()
            norms = np.sqrt(np.maximum(np.diag(co), 1e-12))
            self.similarity = co / (norms[:, None] * norms[None, :])
        else:
            co = (matrix.T @ matrix).toarray()
            freq = np.diag(co)
            union = freq[:, None] + freq[None, :] - co
            self.similarity = np.divide(co, union, out=np.zeros_like(co, dtype=float), where=union != 0)
        np.fill_diagonal(self.similarity, 0.0)
        self.user_history = {str(user): set(group["course_id"].astype(str)) for user, group in train.groupby("student_id")}
        return self

    def recommend(self, student_id: str, top_k: int = 10, exclude_seen: bool = True) -> list[tuple[str, float]]:
        """Score candidates by similarities to the student's training history."""
        if self.similarity is None:
            return []
        history = self.user_history.get(str(student_id), set())
        scores: dict[str, float] = defaultdict(float)
        for item in history:
            if item not in self.item_index:
                continue
            column = self.similarity[self.item_index[item]]
            for index, score in enumerate(column):
                if score > 0:
                    scores[self.item_ids[index]] += float(score)
        if not scores:
            scores = {item: 0.0 for item in self.item_ids}
        ranked = sorted(
            ((item, score) for item, score in scores.items() if not exclude_seen or item not in history),
            key=lambda row: (-row[1], row[0]),
        )
        return ranked[:top_k]
