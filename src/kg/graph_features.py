"""Knowledge graph ranking feature extraction."""

from __future__ import annotations

from collections import defaultdict

import pandas as pd

from src.kg.prereq import PrerequisiteScorer
from src.utils.text import split_tags


class GraphFeatureStore:
    """Compute course and student-history KG features."""

    def __init__(self, courses: pd.DataFrame, edges: pd.DataFrame) -> None:
        self.courses = {str(row.course_id): row._asdict() for row in courses.itertuples(index=False)}
        self.category = {course_id: str(values.get("category", "unknown")) for course_id, values in self.courses.items()}
        self.difficulty = {course_id: str(values.get("difficulty", "")) for course_id, values in self.courses.items()}
        self.popularity = {
            course_id: float(values.get("popularity_train", values.get("popularity", 0)) or 0)
            for course_id, values in self.courses.items()
        }
        self.tags = {course_id: set(split_tags(values.get("tags", ""))) for course_id, values in self.courses.items()}
        self.scorer = PrerequisiteScorer(edges)
        self.concepts = self.scorer.course_concepts

    def history_categories(self, history: list[str]) -> set[str]:
        """Return categories found in student history."""
        return {self.category[item] for item in history if item in self.category}

    def history_tags(self, history: list[str]) -> set[str]:
        """Return tags found in student history."""
        values: set[str] = set()
        for item in history:
            values |= self.tags.get(item, set())
        return values

    def features(self, history: list[str], course_id: str) -> dict[str, float]:
        """Return KG-aware scalar reranking features."""
        history_tag_set = self.history_tags(history)
        course_tags = self.tags.get(course_id, set())
        overlap = len(history_tag_set & course_tags) / max(1, len(course_tags))
        category_match = float(self.category.get(course_id) in self.history_categories(history))
        popularity = self.popularity.get(course_id, 0.0)
        normalized_popularity = popularity / max(1.0, max(self.popularity.values(), default=1.0))
        known_difficulties = {self.difficulty.get(item, "") for item in history}
        target_difficulty = self.difficulty.get(course_id, "")
        difficulty_match = 1.0 if not history or target_difficulty in known_difficulties else 0.65 if target_difficulty != "advanced" else 0.35
        return {
            "prereq_score": self.scorer.calc_prereq_score(history, course_id),
            "popularity": normalized_popularity,
            "difficulty_match": difficulty_match,
            "tag_overlap": overlap,
            "category_match": category_match,
            "concept_count": float(len(self.concepts.get(course_id, set()))),
        }
