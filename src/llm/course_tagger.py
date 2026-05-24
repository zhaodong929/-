"""Course tag generation from KG concepts, text keywords, or optional LLM."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from src.llm.client import LLMClient, parse_json_response
from src.llm.prompts import course_tag_batch_prompt, course_tag_prompt
from src.utils.io import dump_json, load_json
from src.utils.text import extract_keywords, split_tags


def tag_one_course(course: dict, concepts: list[str] | None = None, client: LLMClient | None = None) -> dict:
    """Tag one course with explicit concept preference."""
    concepts = concepts or split_tags(course.get("tags", ""))
    offline = {
        "知识点": (concepts + extract_keywords(f"{course.get('course_name', '')} {course.get('description', '')}", top_n=8))[:10],
        "课程类别": course.get("category", "unknown"),
        "难度": course.get("difficulty", ""),
        "适合人群": ["相关方向学习者"],
        "职业方向": extract_keywords(str(course.get("category", "")), top_n=2),
        "backend": "offline_keyword",
    }
    if client is None:
        return offline
    text = client.call_llm(
        course_tag_prompt({"课程名称": course.get("course_name"), "课程简介": course.get("description"), "课程已有概念": concepts}),
        json.dumps(offline, ensure_ascii=False),
    )
    tagged = parse_json_response(text, offline)
    tagged["backend"] = "dashscope" if client.enabled and tagged != offline else offline["backend"]
    return tagged


def _normalize_tag(course_id: str, value: dict, source: str) -> dict:
    """Normalize batch tag output fields."""
    return {
        "course_id": course_id,
        "knowledge_points": value.get("knowledge_points") or value.get("知识点") or [],
        "category": value.get("category") or value.get("课程类别", ""),
        "difficulty": value.get("difficulty") or value.get("难度", ""),
        "career_directions": value.get("career_directions") or value.get("职业方向") or [],
        "suitable_learners": value.get("suitable_learners") or value.get("适合人群") or [],
        "tag_source": source,
        "model": value.get("model", ""),
    }


def batch_tag_courses(
    courses: pd.DataFrame,
    output_path: str | Path,
    client: LLMClient | None = None,
    strong_client: LLMClient | None = None,
    batch_size: int = 8,
    max_courses: int = 0,
    resume: bool = True,
) -> dict:
    """Tag courses in batches with cheap LLM, strong fallback, then rules."""
    try:
        existing = load_json(output_path, {}) if resume else {}
    except Exception:
        existing = {}
    rows = list(courses.itertuples(index=False))
    if max_courses:
        rows = rows[:max_courses]
    pending = [row for row in rows if str(row.course_id) not in existing]
    counts = {"cheap_llm": 0, "strong_llm": 0, "rule_fallback": 0, "cache_hit": len(rows) - len(pending), "api_calls": 0}
    for start in tqdm(range(0, len(pending), max(1, batch_size)), desc="course tag batches", leave=False):
        batch = pending[start : start + max(1, batch_size)]
        payload = [
            {
                "course_id": str(row.course_id),
                "course_name": row.course_name,
                "description": row.description,
                "concepts": split_tags(row.tags),
                "category": row.category,
                "difficulty": row.difficulty,
            }
            for row in batch
        ]
        parsed = []
        if client is not None:
            fallback = json.dumps([], ensure_ascii=False)
            text = client.call_llm(course_tag_batch_prompt(payload), fallback, task_type="course_tagger", model_role="cheap")
            counts["api_calls"] += 1
            try:
                parsed_value = json.loads(text[text.index("[") : text.rindex("]") + 1])
                parsed = parsed_value if isinstance(parsed_value, list) else []
            except Exception:
                parsed = []
        by_id = {str(item.get("course_id")): item for item in parsed if isinstance(item, dict)}
        for row in batch:
            course_id = str(row.course_id)
            if course_id in by_id:
                existing[course_id] = _normalize_tag(course_id, by_id[course_id], "cheap_llm")
                counts["cheap_llm"] += 1
                continue
            values = row._asdict()
            tagged = tag_one_course(values, split_tags(values.get("tags", "")), strong_client)
            source = "strong_llm" if strong_client is not None and strong_client.enabled and tagged.get("backend") == "dashscope" else "rule_fallback"
            existing[course_id] = _normalize_tag(course_id, tagged, source)
            counts[source] += 1
        dump_json(existing, output_path)
    return {"tags": existing, "summary": counts}


def build_course_tags(courses: pd.DataFrame, output_path: str | Path, client: LLMClient | None = None) -> dict:
    """Build tag JSON for all processed courses."""
    tags = {}
    for row in tqdm(courses.itertuples(index=False), total=len(courses), desc="course tags", leave=False):
        values = row._asdict()
        tags[str(row.course_id)] = tag_one_course(values, split_tags(values.get("tags", "")), client)
    dump_json(tags, output_path)
    return tags
