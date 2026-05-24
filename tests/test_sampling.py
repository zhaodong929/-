"""Tests for paper_subset user-level sampling."""

from __future__ import annotations

import pandas as pd
import unittest

from src.data.sampling import stratified_user_sample


class SamplingTests(unittest.TestCase):
    """Unit tests for paper subset sampling."""

    def test_stratified_user_sampling_keeps_complete_histories(self):
        """Sampling selects users and retains all of their interactions."""
        rows = []
        for user, count in [("u1", 1), ("u2", 2), ("u3", 3), ("u4", 6), ("u5", 11)]:
            for index in range(count):
                rows.append({"student_id": user, "course_id": f"c{index}", "behavior": "enroll", "score": "1", "timestamp": str(index)})
        frame = pd.DataFrame(rows)
        result = stratified_user_sample(frame, sample_frac=1.0, sample_max_users=3, sample_seed=2026)
        self.assertLessEqual(result.report["sampled_users"], 3)
        sampled_users = set(result.interactions["student_id"])
        for user in sampled_users:
            self.assertEqual(
                len(result.interactions[result.interactions["student_id"] == user]),
                len(frame[frame["student_id"] == user]),
            )


if __name__ == "__main__":
    unittest.main()
