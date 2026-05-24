"""Student profile generation with remote or offline mode."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.llm.client import LLMClient, parse_json_response
from src.llm.prompts import profile_prompt
from src.utils.io import dump_json, load_json
from src.utils.text import extract_keywords, split_tags


def offline_profile(student: dict, history_courses: list[dict]) -> dict:
    """Build an explainable rule profile from metadata and course history."""
    interests = split_tags(student.get("interests", ""))
    history_text = " ".join(f"{course.get('course_name', '')} {course.get('tags', '')}" for course in history_courses)
    directions = interests or extract_keywords(history_text, top_n=5)
    grade = str(student.get("grade", "")).strip()
    stage = "入门探索" if len(history_courses) <= 1 else "方向形成" if len(history_courses) <= 3 else "进阶提升"
    if grade:
        stage = f"{grade} {stage}"
    return {
        "基础能力": extract_keywords(history_text, top_n=4),
        "兴趣方向": directions,
        "职业目标": str(student.get("career_goal", "") or "待明确"),
        "适合课程方向": directions[:5],
        "学习阶段": stage,
        "不适合课程": ["概念跨度过大且缺少相关基础的课程"],
        "backend": "offline_rule",
    }


def generate_profile(student: dict, history_courses: list[dict], client: LLMClient | None = None) -> dict:
    """Generate one profile and preserve rule fallback."""
    fallback = offline_profile(student, history_courses)
    if client is None:
        return fallback
    inputs = {
        "专业": student.get("major", ""),
        "年级": student.get("grade", ""),
        "历史课程": [course.get("course_name", course.get("course_id", "")) for course in history_courses],
        "兴趣方向": student.get("interests", ""),
        "职业目标": student.get("career_goal", ""),
    }
    text = client.call_llm(profile_prompt(inputs), json.dumps(fallback, ensure_ascii=False))
    profile = parse_json_response(text, fallback)
    profile["backend"] = "dashscope" if client.enabled and profile != fallback else fallback["backend"]
    return profile


def profile_record(student_id: str, profile: dict, source: str, model: str = "") -> dict:
    """Wrap a profile with provenance fields."""
    return {
        "student_id": student_id,
        "profile_json": profile,
        "profile_text": json.dumps(profile, ensure_ascii=False),
        "profile_source": source,
        "model": model,
    }


def build_student_profiles(
    students: pd.DataFrame,
    train: pd.DataFrame,
    courses: pd.DataFrame,
    output_path: str | Path,
    client: LLMClient | None = None,
    max_users: int = 0,
    resume: bool = True,
    user_scope: str = "all",
) -> dict:
    """Build stored profiles for processed students."""
    course_lookup = {str(row.course_id): row._asdict() for row in courses.itertuples(index=False)}
    history = {str(user): group["course_id"].astype(str).tolist() for user, group in train.groupby("student_id")}
    try:
        profiles = load_json(output_path, {}) if resume else {}
    except Exception:
        profiles = {}
    rows = list(students.itertuples(index=False))
    if user_scope == "sample" and max_users <= 0:
        max_users = 100
    if max_users:
        rows = rows[:max_users]
    for row in rows:
        if str(row.student_id) in profiles:
            continue
        student = row._asdict()
        history_courses = [course_lookup[item] for item in history.get(str(row.student_id), []) if item in course_lookup]
        if history_courses and user_scope not in {"cold_eval", "demo"} and client is None:
            profile = offline_profile(student, history_courses)
            profiles[str(row.student_id)] = profile_record(str(row.student_id), profile, "history_template")
            continue
        profile = generate_profile(student, history_courses, client)
        if client is not None and client.enabled and profile.get("backend") == "dashscope":
            source = "strong_llm" if getattr(client, "model_role", "") == "strong" else "cheap_llm"
            model = client.model
        else:
            source = "rule_fallback"
            model = ""
        profiles[str(row.student_id)] = profile_record(str(row.student_id), profile, source, model)
        dump_json(profiles, output_path)
    dump_json(profiles, output_path)
    return profiles
