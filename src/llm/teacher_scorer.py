"""Teacher scoring for distillation candidates."""

from __future__ import annotations

import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from src.llm.client import LLMClient, parse_json_response
from src.llm.profile_generator import build_student_profiles
from src.llm.prompts import teacher_score_batch_prompt, teacher_score_prompt
from src.models.reranker import FeatureBuilder
from src.utils.io import append_jsonl, iter_jsonl, load_json, read_frame
from src.data.negative_sampling import NegativeSampler


def heuristic_teacher(features: dict[str, float]) -> float:
    """Offline teacher score normalized to 0..1."""
    return float(
        0.4 * features.get("semantic_score", 0.0)
        + 0.3 * features.get("graph_score", 0.0)
        + 0.1 * features.get("prereq_score", 0.0)
        + 0.1 * features.get("tag_overlap", 0.0)
        + 0.1 * features.get("difficulty_match", 0.0)
    )


def load_teacher_scores(path: str | Path) -> dict[tuple[str, str], float]:
    """Load teacher score JSONL into a lookup."""
    scores: dict[tuple[str, str], float] = {}
    for row in iter_jsonl(path):
        if "scores" in row:
            for item in row.get("scores", []):
                if "course_id" in item:
                    value = float(item.get("teacher_score", item.get("score", 0)))
                    if value > 1:
                        value = value / 5.0
                    scores[(str(row["student_id"]), str(item["course_id"]))] = value
        elif "teacher_score" in row:
            scores[(str(row["student_id"]), str(row["course_id"]))] = float(row["teacher_score"])
    return scores


def load_teacher_score_records(path: str | Path) -> dict[tuple[str, str], tuple[float, str]]:
    """Load score and backend for hybrid training policy."""
    values: dict[tuple[str, str], tuple[float, str]] = {}
    for row in iter_jsonl(path):
        backend = str(row.get("teacher_backend", "legacy_unknown"))
        if "scores" in row:
            for item in row.get("scores", []):
                score = float(item.get("teacher_score", item.get("score", 0)))
                if score > 1:
                    score = score / 5.0
                values[(str(row["student_id"]), str(item["course_id"]))] = (score, backend)
        elif "teacher_score" in row:
            values[(str(row["student_id"]), str(row["course_id"]))] = (float(row["teacher_score"]), backend)
    return values


def teacher_backend_counts(path: str | Path) -> dict[str, int]:
    """Count cached teacher source labels for reports."""
    counts: dict[str, int] = {}
    for row in iter_jsonl(path):
        backend = str(row.get("teacher_backend", "legacy_unknown"))
        counts[backend] = counts.get(backend, 0) + 1
    return counts


def candidate_set_hash(student_id: str, course_ids: list[str]) -> str:
    """Stable hash for one user candidate set."""
    return hashlib.sha256(f"{student_id}|{'|'.join(course_ids)}".encode("utf-8")).hexdigest()


def load_or_build_profiles(builder: FeatureBuilder, profile_path: str | Path, client: LLMClient | None = None) -> dict:
    """Load stored profiles or build them from train histories."""
    path = Path(profile_path)
    profiles = load_json(path, {})
    if profiles:
        return profiles
    students_path = builder.processed_dir / "students.csv"
    if not students_path.exists():
        return {}
    return build_student_profiles(
        read_frame(students_path),
        read_frame(builder.processed_dir / "train.csv"),
        read_frame(builder.processed_dir / "courses.csv"),
        path,
        client,
    )


def build_teacher_scores(
    builder: FeatureBuilder,
    output_path: str | Path,
    top_n: int = 30,
    client: LLMClient | None = None,
    max_users: int = 0,
    teacher_policy: str = "hybrid",
    teacher_scope: str = "train_sample",
    seed: int = 2026,
) -> int:
    """Score one user's candidate set with one LLM call, or heuristic fallback."""
    existing_sets = {
        (str(row.get("student_id")), str(row.get("candidate_set_hash")))
        for row in iter_jsonl(output_path)
        if row.get("candidate_set_hash")
    }
    profiles = load_or_build_profiles(builder, Path(output_path).parent / "student_profile.json", client)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    scoped_candidates = scoped_teacher_candidates(builder, teacher_scope, top_n, max_users, seed)
    for student_id, candidate_ids in tqdm(scoped_candidates.items(), desc="teacher scores", leave=False):
        set_hash = candidate_set_hash(student_id, candidate_ids)
        if (student_id, set_hash) in existing_sets:
            continue
        scores = []
        feature_by_course = {}
        for course_id in candidate_ids:
            features = builder.feature_dict(student_id, course_id)
            feature_by_course[course_id] = features
            score = heuristic_teacher(features)
            scores.append({"course_id": course_id, "score": max(1, min(5, round(score * 5))), "reason": "heuristic offline teacher"})
        backend = "heuristic_teacher"
        model = ""
        prompt_hash = ""
        if teacher_policy != "heuristic_only" and client is not None and client.enabled:
            profile = profiles.get(student_id, {})
            if isinstance(profile, dict) and "profile_json" in profile:
                profile = profile["profile_json"]
            history_names = [builder.course_lookup.get(item, {}).get("course_name", item) for item in builder.history.get(student_id, [])]
            candidates = []
            for course_id in candidate_ids:
                course = builder.course_lookup.get(course_id, {})
                features = feature_by_course[course_id]
                candidates.append(
                    {
                        "course_id": course_id,
                        "course_name": course.get("course_name", ""),
                        "description": course.get("description", ""),
                        "tags": course.get("tags", ""),
                        "difficulty": course.get("difficulty", ""),
                        "semantic_score": round(features.get("semantic_score", 0.0), 4),
                        "graph_score": round(features.get("graph_score", 0.0), 4),
                        "prereq_score": round(features.get("prereq_score", 0.0), 4),
                        "popularity": round(features.get("popularity", 0.0), 4),
                    }
                )
            payload = {"student_id": student_id, "structured_learner_profile": profile, "history_courses": history_names, "candidate_courses": candidates}
            prompt = teacher_score_batch_prompt(payload)
            prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            fallback = json.dumps({"student_id": student_id, "scores": scores}, ensure_ascii=False)
            value = parse_json_response(client.call_llm(prompt, fallback, task_type="teacher_scorer", model_role=getattr(client, "model_role", "strong")), {})
            if isinstance(value.get("scores"), list):
                scores = value["scores"]
                backend = "remote_llm_teacher"
                model = client.model
        record = {
            "student_id": student_id,
            "candidate_set_hash": set_hash,
            "model": model,
            "model_role": getattr(client, "model_role", "strong") if backend == "remote_llm_teacher" else "heuristic",
            "teacher_backend": backend,
            "scores": scores,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "prompt_hash": prompt_hash,
        }
        append_jsonl([record], output)
        written += 1
    return written


def scoped_teacher_candidates(
    builder: FeatureBuilder,
    teacher_scope: str,
    top_n: int,
    max_users: int = 0,
    seed: int = 2026,
) -> dict[str, list[str]]:
    """Return user -> candidates for the requested teacher scope."""
    if teacher_scope == "reranker_train_overlap":
        path = builder.processed_dir.parent / "interim" / "reranker_train_candidates.csv"
        if path.exists():
            labeled = read_frame(path)
        else:
            train = read_frame(builder.processed_dir / "train.csv")
            valid = read_frame(builder.processed_dir / "valid.csv")
            test = read_frame(builder.processed_dir / "test.csv")
            courses = read_frame(builder.processed_dir / "courses.csv")
            positives = train[["student_id", "course_id"]].copy()
            positives["label"] = 1
            all_positive = read_frame(builder.processed_dir / "interactions.csv")
            if not valid.empty or not test.empty:
                all_positive = pd.concat([train, valid, test], ignore_index=True)
            sampler = NegativeSampler(train, courses["course_id"].astype(str), seed, all_positive=all_positive)
            labeled = pd.concat([positives, sampler.training_negatives(positives, 1)], ignore_index=True)
        labeled["student_id"] = labeled["student_id"].astype(str)
        labeled["course_id"] = labeled["course_id"].astype(str)
        users = sorted(labeled["student_id"].unique())
        rng = __import__("numpy").random.default_rng(seed)
        if max_users and len(users) > max_users:
            users = sorted(rng.choice(__import__("numpy").array(users), size=max_users, replace=False).astype(str).tolist())
        output: dict[str, list[str]] = {}
        for user_id in users:
            group = labeled[labeled["student_id"] == user_id].copy()
            scored = []
            for course_id in group["course_id"].drop_duplicates().astype(str).tolist():
                features = builder.feature_dict(user_id, course_id)
                base = 0.55 * features.get("semantic_score", 0.0) + 0.45 * features.get("graph_score", 0.0)
                scored.append((course_id, base))
            output[user_id] = [course_id for course_id, _ in sorted(scored, key=lambda row: (-row[1], row[0]))[:top_n]]
        return output
    users = sorted(builder.history)
    if teacher_scope == "cold_eval":
        users = [user for user in users if len(builder.history.get(user, [])) <= 3]
    if max_users and max_users > 0:
        users = users[:max_users]
    return {student_id: builder.candidate_ids(student_id, top_n=top_n) for student_id in users}
