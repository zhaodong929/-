"""Merge generated profile and course tag assets back into processed tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.config import mode_config
from src.utils.io import load_json, read_frame, write_frame
from src.utils.text import clean_text, split_tags


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="")
    return parser.parse_args()


def _list_text(value) -> str:
    if isinstance(value, list):
        return "|".join(clean_text(item) for item in value if clean_text(item))
    return clean_text(value)


def _course_text(row) -> str:
    parts = [
        row.get("course_name", ""),
        row.get("description", ""),
        row.get("tags", ""),
        row.get("category", ""),
        row.get("teacher", ""),
        row.get("school", ""),
        row.get("difficulty", ""),
        row.get("career_direction", ""),
        row.get("suitable_learners", ""),
    ]
    return clean_text(" ".join(str(part) for part in parts if str(part).strip()))


def apply_assets(config: dict) -> None:
    """Apply LLM/rule assets to courses, students, and course_texts."""
    processed = project_path(config, "processed_dir")
    interim = project_path(config, "interim_dir")
    courses = read_frame(processed / "courses.csv")
    students = read_frame(processed / "students.csv")
    course_tags = load_json(interim / "course_tags.json", {})
    profiles = load_json(interim / "student_profile.json", {})

    for column in ("knowledge_points", "career_direction", "suitable_learners"):
        if column not in courses:
            courses[column] = ""
    for index, row in courses.iterrows():
        course_id = str(row["course_id"])
        asset = course_tags.get(course_id, {}) if isinstance(course_tags, dict) else {}
        points = split_tags(row.get("tags", "")) + [
            item for item in (asset.get("knowledge_points") or asset.get("知识点", [])) if isinstance(item, str)
        ]
        deduped = list(dict.fromkeys(clean_text(item) for item in points if clean_text(item)))
        if deduped:
            courses.at[index, "tags"] = "|".join(deduped[:20])
            courses.at[index, "knowledge_points"] = "|".join(deduped[:20])
        if (asset.get("category") or asset.get("课程类别")) and str(row.get("category", "")).lower() in {"", "unknown", "nan"}:
            courses.at[index, "category"] = clean_text(asset.get("category") or asset.get("课程类别"))
        if (asset.get("difficulty") or asset.get("难度")) and not clean_text(row.get("difficulty", "")):
            courses.at[index, "difficulty"] = clean_text(asset.get("difficulty") or asset.get("难度"))
        courses.at[index, "career_direction"] = _list_text(asset.get("career_directions") or asset.get("职业方向", ""))
        courses.at[index, "suitable_learners"] = _list_text(asset.get("suitable_learners") or asset.get("适合人群", ""))

    if "profile_json" not in students:
        students["profile_json"] = "{}"
    if "profile_text" not in students:
        students["profile_text"] = ""
    for index, row in students.iterrows():
        student_id = str(row["student_id"])
        profile = profiles.get(student_id) if isinstance(profiles, dict) else None
        if isinstance(profile, dict) and profile:
            profile_json = profile.get("profile_json", profile)
            students.at[index, "profile_json"] = json.dumps(profile_json, ensure_ascii=False)
            students.at[index, "profile_text"] = clean_text(profile.get("profile_text", json.dumps(profile_json, ensure_ascii=False)))

    course_texts = courses[["course_id"]].copy()
    course_texts["course_text"] = courses.apply(_course_text, axis=1)
    write_frame(courses, processed / "courses.csv")
    write_frame(students, processed / "students.csv")
    write_frame(course_texts, processed / "course_texts.csv")


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = load_config(args.config)
    if args.mode:
        config = mode_config(config, args.mode)
    apply_assets(config)
    print("Applied LLM assets to processed courses, students, and course_texts.")


if __name__ == "__main__":
    main()
