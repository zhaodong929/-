"""End-to-end recommendation service."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import numpy as np

from src.config import load_config, project_path
from src.llm.client import LLMClient
from src.llm.explanation_generator import generate_explanation
from src.llm.model_router import ModelRouter
from src.llm.profile_generator import generate_profile
from src.llm.teacher_scorer import heuristic_teacher
from src.models.llm_skgrec import LLMSKGRec
from src.models.reranker import FEATURE_NAMES
from src.utils.text import split_tags


class RecommenderService:
    """Generate profile, recall, rerank, constrain, and explain courses."""

    def __init__(self, config: dict | None = None) -> None:
        self.config = config or load_config()
        self.processed = project_path(self.config, "processed_dir")
        self.artifacts = project_path(self.config, "artifacts_dir")
        self.model = LLMSKGRec.from_paths(self.processed, self.artifacts)
        self.builder = self.model.builder
        self.router = ModelRouter(self.config)
        profile_route = self.router.resolve("student_profile")
        explanation_route = self.router.resolve("explanation")
        self.profile_client = LLMClient(
            project_path(self.config, "llm_cache"),
            profile_route.model_name,
            self.config["llm"]["base_url"],
            self.config["llm"]["provider"],
            bool(self.config["llm"].get("enable_thinking", True)),
            model_role=profile_route.model_role,
            task_type=profile_route.task_type,
        )
        self.explanation_client = LLMClient(
            project_path(self.config, "llm_cache"),
            explanation_route.model_name,
            self.config["llm"]["base_url"],
            self.config["llm"]["provider"],
            bool(self.config["llm"].get("enable_thinking", True)),
            model_role=explanation_route.model_role,
            task_type=explanation_route.task_type,
        )

    def _history_ids(self, values: dict) -> list[str]:
        requested = values.get("history_course_ids") or values.get("history_courses") or []
        if isinstance(requested, str):
            requested = [part.strip() for part in requested.replace("，", ",").split(",") if part.strip()]
        names = {str(course.get("course_name", "")): course_id for course_id, course in self.builder.course_lookup.items()}
        return [item if item in self.builder.course_lookup else names[item] for item in requested if item in self.builder.course_lookup or item in names]

    def recommend(self, student_input: dict, top_k: int = 10) -> dict:
        """Run full recommendation flow and return JSON-ready results."""
        student_id = str(student_input.get("student_id") or f"demo_{uuid4().hex[:10]}")
        history = self._history_ids(student_input) or self.builder.history.get(student_id, [])
        self.builder.history[student_id] = history
        history_courses = [self.builder.course_lookup[item] for item in history if item in self.builder.course_lookup]
        stored_profile = self.builder.student_profiles.get(student_id, "")
        if stored_profile and stored_profile != "{}" and not any(student_input.get(key) for key in ("major", "grade", "interests", "career_goal")):
            profile = json.loads(stored_profile)
        else:
            profile = generate_profile(student_input, history_courses, self.profile_client)
        profile_text = json.dumps(profile, ensure_ascii=False)
        rows = self.model.rank(student_id, profile_text, max(top_k, 1))
        recommendations = []
        profile_terms = set()
        for key in ("兴趣方向", "适合课程方向", "基础能力"):
            value = profile.get(key, [])
            if isinstance(value, list):
                profile_terms |= {str(item).strip() for item in value if str(item).strip()}
        career_goal = str(profile.get("职业目标", student_input.get("career_goal", "")) or "")
        for row in rows:
            course = self.builder.course_lookup.get(row["course_id"], {})
            tags = split_tags(course.get("tags", ""))
            features = {name: float(row.get(name, 0.0)) for name in FEATURE_NAMES}
            matched_tags = [tag for tag in tags if tag in profile_terms][:8]
            features.update(
                {
                    "matched_tags": matched_tags,
                    "recommendation_sources": row.get("recommendation_sources", []),
                    "career_goal_match": float(bool(career_goal and any(token in str(course.get("career_direction", "")) for token in profile_terms))),
                    "popularity": float(row.get("popularity", 0.0)),
                }
            )
            recommendations.append(
                {
                    "course_id": row["course_id"],
                    "course_name": course.get("course_name", row["course_id"]),
                    "score": round(float(row["score"]), 6),
                    "semantic_score": round(features["semantic_score"], 6),
                    "graph_score": round(features["graph_score"], 6),
                    "prereq_score": round(features["prereq_score"], 6),
                    "tags": tags,
                    "difficulty": course.get("difficulty", ""),
                    "popularity": course.get("popularity", ""),
                    "category": course.get("category", ""),
                    "matched_tags": matched_tags,
                    "recommendation_sources": row.get("recommendation_sources", []),
                    "reason": generate_explanation(profile, {**course, "tags": tags}, features, self.explanation_client),
                }
            )
        return {"student_profile": profile, "recommendations": recommendations}
