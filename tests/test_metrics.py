"""Metric unit tests."""

import unittest

from src.evaluation.metrics import hitrate_at_k, ndcg_at_k, precision_at_k, recall_at_k


class MetricTests(unittest.TestCase):
    """Metric correctness checks."""

    def test_binary_topk_metrics(self):
        """Basic top-k functions return expected hits."""
        ranked = ["a", "b", "c"]
        relevant = {"b"}
        self.assertEqual(precision_at_k(ranked, relevant, 2), 0.5)
        self.assertEqual(recall_at_k(ranked, relevant, 2), 1.0)
        self.assertEqual(hitrate_at_k(ranked, relevant, 1), 0.0)
        self.assertTrue(0 < ndcg_at_k(ranked, relevant, 3) < 1)
