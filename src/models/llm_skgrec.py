"""LLM-SKGRec orchestration model for course ranking."""

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np

from src.llm.teacher_scorer import heuristic_teacher, load_teacher_scores
from src.models.reranker import DistilledReranker, FEATURE_NAMES, FeatureBuilder


class LLMSKGRec:
    """Rank recalled courses from semantic, graph, KG, and teacher features."""

    def __init__(self, builder: FeatureBuilder, reranker: DistilledReranker | None = None, teacher_scores: dict[tuple[str, str], float] | None = None) -> None:
        self.builder = builder
        self.reranker = reranker
        self.teacher_scores = teacher_scores or {}

    @classmethod
    def from_paths(cls, processed_dir: str | Path, artifact_dir: str | Path) -> "LLMSKGRec":
        """Load inference artifacts."""
        artifact_dir = Path(artifact_dir)
        reranker = DistilledReranker.load(artifact_dir / "reranker.pt") if (artifact_dir / "reranker.pt").exists() else None
        interim_scores = Path(processed_dir).parent / "interim" / "teacher_scores.jsonl"
        return cls(FeatureBuilder(processed_dir, artifact_dir), reranker, load_teacher_scores(interim_scores))

    def _optional_teacher_feature(self, student_id: str, course_id: str, values: dict[str, float]) -> float:
        """Prefer cached training teacher scores and otherwise use local heuristic."""
        return float(self.teacher_scores.get((str(student_id), str(course_id)), heuristic_teacher(values)))

    def _write_recall_trace(self, student_id: str, candidate_sources: dict[str, list[str]]) -> None:
        """Append candidate recall provenance without changing ranking logic."""
        try:
            trace_path = self.builder.processed_dir.parent / "interim" / "recall_trace.jsonl"
            trace_path.parent.mkdir(parents=True, exist_ok=True)
            record = {
                "student_id": str(student_id),
                "semantic_candidates": [course_id for course_id, sources in candidate_sources.items() if "semantic" in sources],
                "graph_candidates": [course_id for course_id, sources in candidate_sources.items() if "graph" in sources],
                "popular_candidates": [course_id for course_id, sources in candidate_sources.items() if "popularity" in sources],
                "merged_candidates": [{"course_id": course_id, "sources": sources} for course_id, sources in candidate_sources.items()],
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            with trace_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            return

    def rank(
        self,
        student_id: str,
        profile_text: str = "",
        top_k: int = 10,
        use_kg: bool = True,
        use_teacher: bool = False,
        use_prereq: bool = True,
        use_contrastive: bool = True,
        semantic_only: bool = False,
        graph_only: bool = False,
        use_semantic_recall: bool = True,
        use_graph_recall: bool = True,
        use_popularity_recall: bool = True,
    ) -> list[dict]:
        """Return ranked feature dictionaries for a student."""
        rows = []
        candidate_sources = self.builder.candidate_sources(
            student_id,
            profile_text,
            max(top_k * 3, 30),
            use_semantic_recall=use_semantic_recall,
            use_graph_recall=use_graph_recall,
            use_popularity_recall=use_popularity_recall,
        )
        self._write_recall_trace(student_id, candidate_sources)
        for course_id, sources in candidate_sources.items():
            values = self.builder.feature_dict(student_id, course_id, profile_text, use_contrastive=use_contrastive)
            values["teacher_score"] = self._optional_teacher_feature(student_id, course_id, values) if use_teacher else 0.0
            if not use_kg:
                for name in ("prereq_score", "popularity", "difficulty_match", "tag_overlap", "category_match"):
                    values[name] = 0.0
            vector = np.asarray([[values[name] for name in FEATURE_NAMES]], dtype=np.float32)
            if semantic_only:
                score = values["semantic_score"]
            elif graph_only:
                score = values["graph_score"]
            elif self.reranker is not None:
                score = float(self.reranker.predict_proba(vector)[0])
            else:
                score = heuristic_teacher(values)
            if use_prereq:
                score *= 0.7 + 0.3 * values["prereq_score"]
            rows.append({"course_id": course_id, "score": float(score), "recommendation_sources": sources, **values})
        return sorted(rows, key=lambda row: (-row["score"], row["course_id"]))[:top_k]

    def recommend_ids(self, student_id: str, top_k: int = 10, profile_text: str = "", **kwargs) -> list[tuple[str, float]]:
        """Evaluator-friendly id-score output."""
        return [(row["course_id"], row["score"]) for row in self.rank(student_id, profile_text, top_k, **kwargs)]
