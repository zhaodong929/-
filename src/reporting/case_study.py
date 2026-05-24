"""Generate recommendation case studies from real artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import project_path
from src.llm.teacher_scorer import heuristic_teacher
from src.models.llm_skgrec import LLMSKGRec
from src.models.reranker import FEATURE_NAMES
from src.reporting.loaders import load_teacher_scores, report_dirs
from src.utils.io import read_frame


def _safe_json(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text or "{}")
        return value if isinstance(value, dict) else {}
    except json.JSONDecodeError:
        return {}


def _teacher_lookup(config: dict[str, Any]) -> dict[tuple[str, str], tuple[float, str]]:
    rows = load_teacher_scores(config)
    lookup: dict[tuple[str, str], tuple[float, str]] = {}
    for row in rows.itertuples(index=False):
        lookup[(str(row.student_id), str(row.course_id))] = (float(row.teacher_score), str(row.teacher_backend))
    return lookup


def _profile_for(builder, student_id: str) -> tuple[dict[str, Any], str, str]:
    raw = builder.student_profiles.get(str(student_id), "{}")
    profile = _safe_json(raw)
    source = str(profile.get("profile_source") or profile.get("backend") or "processed_profile")
    return profile, json.dumps(profile, ensure_ascii=False), source


def _select_users(train: pd.DataFrame, test: pd.DataFrame, num_cases: int) -> list[tuple[str, str]]:
    train_counts = train.groupby("student_id").size().to_dict() if not train.empty else {}
    users = sorted(test["student_id"].astype(str).unique()) if not test.empty else []
    selected: list[tuple[str, str]] = []
    if users:
        selected.append(("simulated_zero_history", users[0]))
    for label, predicate in [
        ("cold_few", lambda count: 2 <= count <= 3),
        ("warm", lambda count: count >= 4),
        ("cold_zero_or_one", lambda count: count <= 1),
    ]:
        for user in users:
            if all(user != item[1] for item in selected) and predicate(int(train_counts.get(user, 0))):
                selected.append((label, user))
                break
    for user in users:
        if len(selected) >= num_cases:
            break
        if all(user != item[1] for item in selected):
            selected.append(("observed", user))
    return selected[:num_cases]


def _template_explanation(course: dict[str, Any], features: dict[str, float], sources: list[str]) -> str:
    parts = [
        f"semantic_score={features.get('semantic_score', 0):.3f}",
        f"graph_score={features.get('graph_score', 0):.3f}",
        f"prereq_score={features.get('prereq_score', 0):.3f}",
    ]
    if features.get("tag_overlap", 0) > 0:
        parts.append(f"tag_overlap={features.get('tag_overlap', 0):.3f}")
    if features.get("difficulty_match", 0) > 0:
        parts.append("difficulty_match=1")
    return f"课程 `{course.get('course_name', course.get('course_id', ''))}` 来自 {','.join(sources) or 'unknown'} 召回；排序依据为 " + "，".join(parts) + "。"


def build_case(config: dict[str, Any], student_id: str, group: str, top_k: int = 5) -> dict[str, Any]:
    """Build one case study without remote LLM calls."""
    processed = project_path(config, "processed_dir")
    artifacts = project_path(config, "artifacts_dir")
    model = LLMSKGRec.from_paths(processed, artifacts)
    builder = model.builder
    teacher_lookup = _teacher_lookup(config)
    profile, profile_text, profile_source = _profile_for(builder, student_id)
    history = [] if group == "simulated_zero_history" else builder.history.get(str(student_id), [])
    synthetic_id = f"sim_zero:{student_id}" if group == "simulated_zero_history" else str(student_id)
    if group == "simulated_zero_history":
        builder.history[synthetic_id] = []
    active_profile_text = profile_text if profile_text != "{}" else "simulated cold-start learner profile"
    candidate_sources = builder.candidate_sources(synthetic_id, active_profile_text, max(top_k * 3, 15), history_override=history)
    semantic_candidates = [cid for cid, src in candidate_sources.items() if "semantic" in src]
    graph_candidates = [cid for cid, src in candidate_sources.items() if "graph" in src]
    popular_candidates = [cid for cid, src in candidate_sources.items() if "popularity" in src]
    rows = []
    for course_id, sources in candidate_sources.items():
        features = builder.feature_dict(synthetic_id, course_id, active_profile_text, history_override=history)
        vector = np.asarray([[features[name] for name in FEATURE_NAMES]], dtype=np.float32)
        final_score = float(model.reranker.predict_proba(vector)[0]) if model.reranker is not None else heuristic_teacher(features)
        teacher_score, teacher_source = teacher_lookup.get((str(student_id), str(course_id)), (heuristic_teacher(features), "heuristic_teacher"))
        course = builder.course_lookup.get(course_id, {})
        rows.append(
            {
                "course_id": course_id,
                "course_name": course.get("course_name", course_id),
                "semantic_score": float(features.get("semantic_score", 0)),
                "graph_score": float(features.get("graph_score", 0)),
                "prereq_score": float(features.get("prereq_score", 0)),
                "popularity": float(features.get("popularity", 0)),
                "tag_overlap": float(features.get("tag_overlap", 0)),
                "difficulty_match": float(features.get("difficulty_match", 0)),
                "teacher_score": float(teacher_score),
                "teacher_source": teacher_source,
                "final_score": final_score,
                "sources": sources,
            }
        )
    rows = sorted(rows, key=lambda item: (-item["final_score"], item["course_id"]))
    final_topk = rows[:top_k]
    explanations = [
        _template_explanation(builder.course_lookup.get(row["course_id"], {}), row, row["sources"])
        for row in final_topk
    ]
    return {
        "student_id": str(student_id),
        "group": group,
        "student_input": {
            "student_id": str(student_id),
            "history_courses": history,
            "note": "simulated zero-history case" if group == "simulated_zero_history" else "history from train.csv",
        },
        "structured_profile": profile,
        "profile_source": profile_source if group != "simulated_zero_history" else f"simulated_zero_history/{profile_source}",
        "profile_embedding_model": config.get("embedding", {}).get("model", "text-embedding-v4"),
        "candidate_recall": {
            "semantic_candidates": semantic_candidates,
            "graph_candidates": graph_candidates,
            "popularity_candidates": popular_candidates,
            "merged_candidates": [{"course_id": cid, "sources": src} for cid, src in candidate_sources.items()],
        },
        "rerank_features": rows,
        "final_topk": final_topk,
        "explanations": explanations,
    }


def write_case_markdown(case: dict[str, Any], path: str | Path) -> None:
    """Write a human-readable case study."""
    path = Path(path)
    lines = [
        f"# Case Study: {case['student_id']}",
        "",
        "## 1. 学生基本信息",
        f"- group: `{case.get('group', '')}`",
        f"- profile_source: `{case.get('profile_source', '')}`",
        f"- history_courses: `{len(case.get('student_input', {}).get('history_courses', []))}`",
        "",
        "## 2. 结构化学生画像",
        "```json",
        json.dumps(case.get("structured_profile", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## 3. 候选召回来源",
        f"- semantic_candidates: `{len(case['candidate_recall']['semantic_candidates'])}`",
        f"- graph_candidates: `{len(case['candidate_recall']['graph_candidates'])}`",
        f"- popularity_candidates: `{len(case['candidate_recall']['popularity_candidates'])}`",
        "",
        "## 4. Top-N 候选课程及来源",
        "| course_id | sources |",
        "|---|---|",
    ]
    for item in case["candidate_recall"]["merged_candidates"][:15]:
        lines.append(f"| `{item['course_id']}` | {', '.join(item.get('sources', []))} |")
    lines += [
        "",
        "## 5. 重排序特征表",
        "| course | semantic | graph | prereq | popularity | tag_overlap | difficulty | teacher | final | sources |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in case["rerank_features"][:15]:
        lines.append(
            f"| {row['course_name']} | {row['semantic_score']:.3f} | {row['graph_score']:.3f} | {row['prereq_score']:.3f} | "
            f"{row['popularity']:.3f} | {row['tag_overlap']:.3f} | {row['difficulty_match']:.3f} | "
            f"{row['teacher_score']:.3f} ({row['teacher_source']}) | {row['final_score']:.3f} | {', '.join(row['sources'])} |"
        )
    lines += [
        "",
        "## 6. 最终 Top-K 推荐",
        "| rank | course | final_score |",
        "|---:|---|---:|",
    ]
    for index, row in enumerate(case["final_topk"], start=1):
        lines.append(f"| {index} | {row['course_name']} | {row['final_score']:.3f} |")
    lines += ["", "## 7. 推荐解释"]
    lines += [f"- {text}" for text in case.get("explanations", [])]
    lines += [
        "",
        "## 8. 简短分析",
        "该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_case_studies(config: dict[str, Any], num_cases: int = 5) -> list[Path]:
    """Generate JSON and Markdown case studies."""
    dirs = report_dirs(config)
    processed = project_path(config, "processed_dir")
    train = read_frame(processed / "train.csv")
    test = read_frame(processed / "test.csv")
    paths = []
    for group, student_id in _select_users(train, test, num_cases):
        case = build_case(config, student_id, group)
        stem = f"case_user_{str(student_id).replace(':', '_').replace('/', '_')}"
        json_path = dirs["cases"] / f"{stem}.json"
        md_path = dirs["cases"] / f"{stem}.md"
        json_path.write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
        write_case_markdown(case, md_path)
        paths.extend([json_path, md_path])
    return paths
