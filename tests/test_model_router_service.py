"""ModelRouter routing tests for online service tasks."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config
from src.llm.model_router import ModelRouter


class ModelRouterServiceTests(unittest.TestCase):
    """Ensure online and offline LLM tasks resolve to the intended model tiers."""

    def setUp(self) -> None:
        self.router = ModelRouter(load_config())

    def test_student_profile_routes_to_cheap(self) -> None:
        route = self.router.resolve("student_profile")
        self.assertEqual(route.model_role, "cheap")
        self.assertEqual(route.model_name, "qwen3.6-flash")

    def test_explanation_routes_to_cheap(self) -> None:
        route = self.router.resolve("explanation")
        self.assertEqual(route.model_role, "cheap")
        self.assertEqual(route.model_name, "qwen3.6-flash")

    def test_teacher_scorer_routes_to_strong(self) -> None:
        route = self.router.resolve("teacher_scorer")
        self.assertEqual(route.model_role, "strong")
        self.assertEqual(route.model_name, "qwen3.6-plus-2026-04-02")

    def test_high_quality_explanation_routes_to_strong(self) -> None:
        route = self.router.resolve("high_quality_explanation")
        self.assertEqual(route.model_role, "strong")
        self.assertEqual(route.model_name, "qwen3.6-plus-2026-04-02")


if __name__ == "__main__":
    unittest.main()
