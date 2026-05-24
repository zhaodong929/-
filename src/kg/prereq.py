"""Prerequisite and soft concept coverage scoring."""

from __future__ import annotations

from collections import defaultdict

import pandas as pd


class PrerequisiteScorer:
    """Score whether student history supports a candidate course."""

    def __init__(self, edges: pd.DataFrame) -> None:
        self.concept_prerequisites: dict[str, set[str]] = defaultdict(set)
        self.course_concepts: dict[str, set[str]] = defaultdict(set)
        self.related: dict[str, set[str]] = defaultdict(set)
        for row in edges.itertuples(index=False):
            head, tail, relation = str(row.head), str(row.tail), str(row.relation)
            if relation in {"concept_prerequisite", "prerequisite_of"} and head.startswith("concept:") and tail.startswith("concept:"):
                self.concept_prerequisites[tail[8:]].add(head[8:])
            elif relation == "has_concept" and head.startswith("course:") and tail.startswith("concept:"):
                self.course_concepts[head[7:]].add(tail[8:])
            elif relation == "related_to" and head.startswith("course:") and tail.startswith("course:"):
                self.related[head[7:]].add(tail[7:])

    def calc_prereq_score(self, student_history: list[str] | set[str], course_id: str) -> float:
        """Return concept dependency coverage with overlap fallback."""
        history = {str(item) for item in student_history}
        candidate_concepts = self.course_concepts.get(str(course_id), set())
        required = set().union(*(self.concept_prerequisites.get(concept, set()) for concept in candidate_concepts)) if candidate_concepts else set()
        history_concepts = set().union(*(self.course_concepts.get(item, set()) for item in history)) if history else set()
        if required:
            return len(required & history_concepts) / len(required)
        return len(candidate_concepts & history_concepts) / len(candidate_concepts) if candidate_concepts else 0.5

    def required_concepts(self, course_id: str) -> set[str]:
        """Return prerequisite concepts required by a candidate course."""
        candidate = self.course_concepts.get(str(course_id), set())
        return set().union(*(self.concept_prerequisites.get(concept, set()) for concept in candidate)) if candidate else set()

    def prereq_filter(self, ranked_courses: list[tuple[str, float]], student_history: list[str] | set[str], min_score: float = 0.05) -> list[tuple[str, float]]:
        """Keep candidates with some support and downweight soft gaps."""
        rows = []
        for course_id, score in ranked_courses:
            prereq = self.calc_prereq_score(student_history, course_id)
            if prereq >= min_score or not self.required_concepts(course_id):
                rows.append((course_id, float(score) * (0.7 + 0.3 * prereq)))
        return sorted(rows, key=lambda row: (-row[1], row[0]))
