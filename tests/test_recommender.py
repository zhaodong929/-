"""Small baseline recommender test."""

import unittest

import pandas as pd

from src.kg.prereq import PrerequisiteScorer
from src.models.popularity import PopularityRecommender


class RecommenderTests(unittest.TestCase):
    """Baseline behavior checks."""

    def test_popularity_excludes_seen(self):
        """Popularity ranking does not repeat training course."""
        train = pd.DataFrame({"student_id": ["u1", "u2", "u2"], "course_id": ["a", "a", "b"]})
        rows = PopularityRecommender().fit(train, ["a", "b", "c"]).recommend("u1", 3)
        self.assertNotEqual(rows[0][0], "a")

    def test_concept_prerequisite_coverage(self):
        """Prerequisite scorer covers concept dependencies from history concepts."""
        edges = pd.DataFrame(
            [
                {"head": "course:h", "relation": "has_concept", "tail": "concept:K_base", "weight": 1},
                {"head": "course:c", "relation": "has_concept", "tail": "concept:K_target", "weight": 1},
                {"head": "concept:K_base", "relation": "concept_prerequisite", "tail": "concept:K_target", "weight": 1},
            ]
        )
        self.assertEqual(PrerequisiteScorer(edges).calc_prereq_score(["h"], "c"), 1.0)
