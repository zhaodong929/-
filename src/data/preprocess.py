"""Normalize MOOCCube releases into recommendation tables."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.data.mooccube_loader import MOOCCubeLoader, first_present
from src.data.sampling import stratified_user_sample, write_sampling_report
from src.data.splitter import split_interactions
from src.utils.io import ensure_dir, write_frame
from src.utils.logging import MarkdownLog
from src.utils.text import clean_text, extract_keywords


COURSE_COLUMNS = [
    "course_id",
    "course_name",
    "description",
    "category",
    "teacher",
    "school",
    "difficulty",
    "popularity",
    "popularity_train",
    "raw_popularity",
    "tags",
    "raw_text",
]
STUDENT_COLUMNS = ["student_id", "major", "grade", "interests", "career_goal", "profile_text", "profile_json"]
INTERACTION_COLUMNS = ["student_id", "course_id", "behavior", "score", "timestamp"]


def concept_label(value: Any) -> str:
    """Use readable suffixes for MOOCCube concept identifiers."""
    text = clean_text(value)
    return text[2:] if text.startswith("K_") else text


def category_from_concepts(concepts: list[str]) -> str:
    """Infer a category from concept identifiers with field suffixes."""
    fields = [concept.rsplit("_", 1)[-1] for concept in concepts if "_" in concept]
    return Counter(fields).most_common(1)[0][0] if fields else "unknown"


def relation_lookup(frame: pd.DataFrame) -> dict[str, list[str]]:
    """Build tail course -> relation head ids lookup."""
    lookup: dict[str, list[str]] = defaultdict(list)
    if frame.empty:
        return lookup
    for row in frame.itertuples(index=False):
        lookup[str(row.tail)].append(str(row.head))
    return lookup


def build_edges(
    courses: pd.DataFrame,
    course_concepts: pd.DataFrame,
    prerequisites: pd.DataFrame,
) -> pd.DataFrame:
    """Construct static KG edges without student interaction leakage."""
    edges: list[dict[str, object]] = []
    for row in course_concepts.itertuples(index=False):
        edges.append({"head": f"course:{row.head}", "relation": "has_concept", "tail": f"concept:{row.tail}", "weight": 1.0})
    for row in courses.itertuples(index=False):
        edges.append({"head": f"course:{row.course_id}", "relation": "belongs_to", "tail": f"category:{row.category}", "weight": 1.0})
        edges.append({"head": f"course:{row.course_id}", "relation": "difficulty", "tail": f"difficulty:{row.difficulty}", "weight": 1.0})
        if clean_text(row.teacher):
            edges.append({"head": f"course:{row.course_id}", "relation": "taught_by", "tail": f"teacher:{row.teacher}", "weight": 1.0})
        if clean_text(row.school):
            edges.append({"head": f"course:{row.course_id}", "relation": "offered_by", "tail": f"school:{row.school}", "weight": 1.0})
    for row in prerequisites.itertuples(index=False):
        edges.append({"head": f"concept:{row.head}", "relation": "concept_prerequisite", "tail": f"concept:{row.tail}", "weight": 1.0})
    return pd.DataFrame(edges, columns=["head", "relation", "tail", "weight"]).drop_duplicates()


def learned_edges(train: pd.DataFrame) -> pd.DataFrame:
    """Build train-only student learned course edges."""
    rows = [
        {"head": f"student:{row.student_id}", "relation": "learned", "tail": f"course:{row.course_id}", "weight": 1.0}
        for row in train.itertuples(index=False)
    ]
    return pd.DataFrame(rows, columns=["head", "relation", "tail", "weight"]).drop_duplicates()


def sample_quick_interactions(
    interactions: pd.DataFrame,
    max_users: int,
    max_courses: int,
    min_user_interactions: int,
    seed: int,
    log: MarkdownLog,
) -> pd.DataFrame:
    """Sample users and optional courses without relying on raw file order."""
    rng = np.random.default_rng(seed)
    users = np.array(sorted(interactions["student_id"].astype(str).unique()))
    if max_users > 0 and len(users) > max_users:
        users = np.sort(rng.choice(users, size=max_users, replace=False))
        interactions = interactions[interactions["student_id"].astype(str).isin(set(users))].copy()
        log.note(f"Quick sampled `{len(users)}` users with seed `{seed}` and preserved their loaded course histories.")
    active_courses = np.array(sorted(interactions["course_id"].astype(str).unique()))
    if max_courses > 0 and len(active_courses) > max_courses:
        active_courses = np.sort(rng.choice(active_courses, size=max_courses, replace=False))
        interactions = interactions[interactions["course_id"].astype(str).isin(set(active_courses))].copy()
        log.note(f"Quick sampled `{len(active_courses)}` active courses with seed `{seed}`; user histories were filtered to the sampled course catalog.")
    counts = interactions.groupby("student_id")["course_id"].transform("nunique")
    interactions = interactions[counts >= max(2, min_user_interactions)].copy()
    log.note(f"Quick retained `{interactions['student_id'].nunique()}` users after min-interaction filtering.")
    return interactions


def normalize_processed_data(
    loader: MOOCCubeLoader,
    output_dir: Path,
    report_path: Path,
    mode: str,
    seed: int,
    run_options: dict[str, Any] | None = None,
) -> dict[str, pd.DataFrame]:
    """Build CSV tables and split files from adaptive loader outputs."""
    output_dir = ensure_dir(output_dir)
    log = MarkdownLog(report_path, "Preprocess Log")
    loaded = loader.load_all()
    raw_courses = loaded["courses"]
    interactions = loaded["interactions"].copy()
    if interactions.empty:
        raise ValueError("No user-course interactions were detected.")
    interactions = interactions.rename(columns={"user_id": "student_id", "item_id": "course_id"})
    for column, default in zip(INTERACTION_COLUMNS, ("", "", "enroll", "1", "")):
        if column not in interactions:
            interactions[column] = default
    interactions = interactions[INTERACTION_COLUMNS].astype(str)
    interactions = interactions[(interactions["student_id"] != "") & (interactions["course_id"] != "")]
    options = run_options or {}
    min_interactions = int(options.get("min_user_interactions", 2 if mode == "quick" else 3))
    paper_mode = mode in {"paper_subset", "sampled_full"}
    raw_interactions_full = interactions.copy()
    raw_user_count = int(raw_interactions_full["student_id"].nunique())
    raw_interaction_count = int(len(raw_interactions_full))
    sampling_stats: dict[str, Any] = {}
    if mode in {"quick", "api_quick"}:
        interactions = sample_quick_interactions(
            interactions,
            int(options.get("max_users", 0)),
            int(options.get("max_courses", 0)),
            min_interactions,
            seed,
            log,
        )
        if int(options.get("max_interactions", 0)):
            log.note("Quick `max_interactions` is not a head truncation limit; user and course sampling preserve reproducibility instead.")
    elif paper_mode:
        sample = stratified_user_sample(
            interactions,
            float(options.get("sample_frac", 0.33)),
            int(options.get("sample_max_users", 10000)),
            int(options.get("sample_seed", seed)),
            str(options.get("sample_strategy", "stratified_user")),
        )
        interactions = sample.interactions
        sampling_stats.update(sample.report)
        log.note(
            "Paper subset sampled users with stratified_user strategy and preserved complete histories before split: "
            f"`{sampling_stats.get('sampled_users', 0)}` users, `{sampling_stats.get('sampled_interactions', 0)}` interactions."
        )
    raw_popularity = raw_interactions_full["course_id"].value_counts().to_dict()
    course_concepts = loaded["course_concepts"].astype(str) if not loaded["course_concepts"].empty else pd.DataFrame(columns=["head", "tail"])
    by_course: dict[str, list[str]] = defaultdict(list)
    for row in course_concepts.itertuples(index=False):
        by_course[str(row.head)].append(concept_label(row.tail))
    teacher_lookup = relation_lookup(loaded["teacher_courses"])
    school_lookup = relation_lookup(loaded["school_courses"])
    course_rows = []
    raw_records = raw_courses.to_dict("records")
    if not raw_records:
        raw_records = [{"id": course_id, "name": course_id} for course_id in sorted(interactions["course_id"].unique())]
        log.note("Course entity table missing; constructed courses from interaction course ids.")
    for record in raw_records:
        course_id = str(first_present(record, ("course_id", "id", "item_id", "core_id")))
        if not course_id:
            continue
        name = clean_text(first_present(record, ("course_name", "name", "title", "display_name"), course_id))
        description = clean_text(first_present(record, ("description", "about", "intro", "summary", "prerequisites")))
        concepts = by_course.get(course_id, [])
        category = clean_text(first_present(record, ("category", "field", "subject"), category_from_concepts(concepts)))
        difficulty_value = first_present(record, ("difficulty", "level"), "")
        if not difficulty_value:
            complexity = len(description) / 700 + len(concepts) / 12
            difficulty_value = "advanced" if complexity >= 3 else "intermediate" if complexity >= 1.3 else "beginner"
        tags = extract_keywords(f"{name} {description}", extras=concepts[:10])
        course_rows.append(
            {
                "course_id": course_id,
                "course_name": name or course_id,
                "description": description,
                "category": category or "unknown",
                "teacher": "|".join(teacher_lookup.get(course_id, [])[:3]),
                "school": "|".join(school_lookup.get(course_id, [])[:3]),
                "difficulty": clean_text(difficulty_value),
                "popularity": 0,
                "popularity_train": 0,
                "raw_popularity": int(raw_popularity.get(course_id, 0)),
                "tags": "|".join(tags),
                "raw_text": clean_text(f"{name} {description} {' '.join(concepts[:20])}"),
            }
        )
    courses = pd.DataFrame(course_rows, columns=COURSE_COLUMNS).drop_duplicates("course_id")
    raw_course_count = int(len(courses))
    active_course_ids = set(interactions["course_id"])
    if paper_mode:
        log.note("Paper subset keeps the full course table and full course-side KG where available; only user interactions are sampled.")
    else:
        courses = courses[courses["course_id"].isin(active_course_ids)].copy()
    if courses.empty:
        raise ValueError("Course entities did not overlap interactions after normalization.")
    interactions = interactions[interactions["course_id"].isin(set(courses["course_id"]))].drop_duplicates(["student_id", "course_id"])
    sampled_users_before_split = set(interactions["student_id"].astype(str).unique())
    split = split_interactions(interactions, min_user_interactions=min_interactions, seed=seed)
    retained_users = set(split.train["student_id"].astype(str)) | set(split.valid["student_id"].astype(str)) | set(split.test["student_id"].astype(str))
    if retained_users:
        interactions = interactions[interactions["student_id"].astype(str).isin(retained_users)].copy()
    students = pd.DataFrame({"student_id": sorted(retained_users or sampled_users_before_split)})
    students = students.assign(major="", grade="", interests="", career_goal="", profile_text="", profile_json="{}")
    log.note("Student major, grade, interests, and career fields are absent in MOOCCube users; students were constructed from sampled interactions with empty optional fields.")
    train_popularity = split.train["course_id"].astype(str).value_counts().to_dict()
    courses["popularity_train"] = courses["course_id"].map(train_popularity).fillna(0).astype(int)
    courses["popularity"] = courses["popularity_train"]
    log.note("Missing course difficulty values are estimated from description length and concept count only; experiment popularity uses train split only.")
    log.note("Missing tags are extracted offline from course name, description, and course-concept relations.")
    text_frame = courses[["course_id", "raw_text"]].rename(columns={"raw_text": "course_text"})
    prerequisites = loaded["prerequisites"].astype(str) if not loaded["prerequisites"].empty else pd.DataFrame(columns=["head", "tail"])
    if prerequisites.empty:
        log.note("No concept prerequisite dependency detected; KG stage will use course concept overlap for fallback prerequisite scores.")
    else:
        log.note(f"Detected {len(prerequisites)} concept dependency rows and stored them as concept prerequisite edges, not course prerequisites.")
    static_edges = build_edges(courses, course_concepts[course_concepts["head"].isin(set(courses["course_id"]))], prerequisites)
    train_edges = learned_edges(split.train)
    edge_frame = pd.concat([static_edges, train_edges], ignore_index=True).drop_duplicates(["head", "relation", "tail"])
    if paper_mode:
        sampling_stats.update(
            {
                "mode": mode,
                "raw_users": raw_user_count,
                "sampled_users": int(len(retained_users)),
                "raw_interactions": raw_interaction_count,
                "sampled_interactions": int(len(interactions)),
                "raw_courses": raw_course_count,
                "retained_courses": int(len(courses)),
                "raw_kg_edges": int(len(static_edges) + raw_interaction_count),
                "retained_kg_edges": int(len(edge_frame)),
                "keep_all_courses": True,
                "keep_all_course_kg": True,
                "train_interactions": int(len(split.train)),
                "valid_interactions": int(len(split.valid)),
                "test_interactions": int(len(split.test)),
                "course_coverage": float(interactions["course_id"].nunique() / max(1, len(courses))),
                "interaction_retention_ratio": float(len(interactions) / max(1, raw_interaction_count)),
                "filtered_out_users": int(len(sampled_users_before_split - retained_users)),
                "filtered_out_interactions": int(sampling_stats.get("sampled_interactions", len(interactions)) - len(interactions)),
                "filter_rules": f"drop duplicate student-course pairs; keep users with at least {max(2, min_interactions)} interactions for leave-one-out split",
            }
        )
        write_sampling_report(report_path.parent / "sampling_report.md", sampling_stats)
    tables = {
        "courses": courses,
        "students": students[STUDENT_COLUMNS],
        "interactions": interactions[INTERACTION_COLUMNS],
        "kg_edges": edge_frame,
        "kg_static_edges": static_edges,
        "kg_train_edges": train_edges,
        "course_texts": text_frame,
        "train": split.train,
        "valid": split.valid,
        "test": split.test,
    }
    for name, frame in tables.items():
        write_frame(frame, output_dir / f"{name}.csv")
    summary = {name: len(frame) for name, frame in tables.items()}
    log.note(f"Processed table sizes: `{json.dumps(summary, ensure_ascii=False)}`.")
    return tables
