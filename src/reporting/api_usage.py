"""Global API usage aggregation from caches, logs, and teacher score files."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import project_path
from src.utils.io import ensure_dir, load_json


def _jsonl(path: Path) -> list[dict[str, Any]]:
    """Read JSONL rows and skip malformed records."""
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def summarize_api_usage(config: dict[str, Any], mode: str = "unknown") -> dict[str, Any]:
    """Summarize global API usage across all persisted local artifacts."""
    interim = project_path(config, "interim_dir")
    artifacts = project_path(config, "artifacts_dir")
    manifest = load_json(artifacts / "run_manifest.json", {})
    llm_rows = _jsonl(project_path(config, "llm_cache"))
    hit_rows = _jsonl(interim / "api_call_log.jsonl")
    embedding_rows = _jsonl(project_path(config, "embedding_cache"))
    teacher_rows = _jsonl(interim / "teacher_scores.jsonl")

    remote_llm_rows = [row for row in llm_rows if not row.get("cache_hit")]
    llm_cache_hits = [row for row in hit_rows if row.get("cache_hit")]
    remote_by_model = Counter(str(row.get("actual_model") or row.get("model") or "unknown") for row in remote_llm_rows)
    hit_by_model = Counter(str(row.get("actual_model") or row.get("model") or "unknown") for row in llm_cache_hits)
    remote_by_role = Counter(str(row.get("model_role") or "unknown") for row in remote_llm_rows)
    hit_by_role = Counter(str(row.get("model_role") or "unknown") for row in llm_cache_hits)
    remote_by_task = Counter(str(row.get("task_type") or "unknown") for row in remote_llm_rows)
    hit_by_task = Counter(str(row.get("task_type") or "unknown") for row in llm_cache_hits)
    teacher_backend = Counter(str(row.get("teacher_backend") or "unknown") for row in teacher_rows)
    teacher_models = Counter(str(row.get("model") or "unknown") for row in teacher_rows)
    fallback_count = sum(1 for row in llm_rows if row.get("fallback_used")) + sum(1 for row in embedding_rows if row.get("fallback_used"))

    cheap_model = str(manifest.get("cheap_model") or config.get("llm", {}).get("cheap_model", "qwen3.6-flash"))
    strong_model = str(manifest.get("strong_model") or config.get("llm", {}).get("strong_model", "qwen3.6-plus"))
    strong_aliases = {strong_model, str(config.get("llm", {}).get("model", "")), "qwen3.6-plus", "qwen3.6-plus-2026-04-02"}

    cheap_remote = sum(count for model, count in remote_by_model.items() if model == cheap_model)
    strong_remote = sum(count for model, count in remote_by_model.items() if model in strong_aliases)
    cheap_hits = sum(count for model, count in hit_by_model.items() if model == cheap_model)
    strong_hits = sum(count for model, count in hit_by_model.items() if model in strong_aliases)
    if not cheap_remote:
        cheap_remote = remote_by_role.get("cheap", 0)
    if not strong_remote:
        strong_remote = remote_by_role.get("strong", 0)
    if not cheap_hits:
        cheap_hits = hit_by_role.get("cheap", 0)
    if not strong_hits:
        strong_hits = hit_by_role.get("strong", 0)

    return {
        "mode": mode,
        "scope": "global_history",
        "cheap_model": cheap_model,
        "strong_model": strong_model,
        "embedding_model": manifest.get("embedding_model", config.get("embedding", {}).get("model", "")),
        "remote_llm_calls": len(remote_llm_rows),
        "llm_cache_hits": len(llm_cache_hits),
        "llm_cache_misses": len(remote_llm_rows),
        "cheap_model_remote_calls": int(cheap_remote),
        "strong_model_remote_calls": int(strong_remote),
        "cheap_model_cache_hits": int(cheap_hits),
        "strong_model_cache_hits": int(strong_hits),
        "embedding_remote_calls": len(embedding_rows),
        "embedding_cache_hits": sum(1 for row in embedding_rows if row.get("cache_hit")),
        "teacher_scoring_remote_records": int(teacher_backend.get("remote_llm_teacher", 0)),
        "teacher_scoring_heuristic_records": int(teacher_backend.get("heuristic_teacher", 0)),
        "teacher_scoring_score_rows": int(sum(len(row.get("scores", [])) for row in teacher_rows if isinstance(row.get("scores"), list))),
        "course_tagger_remote_calls": int(remote_by_task.get("course_tagger", 0)),
        "student_profile_remote_calls": int(remote_by_task.get("student_profile", 0)),
        "teacher_scorer_remote_calls": int(remote_by_task.get("teacher_scorer", 0)),
        "explanation_remote_calls": int(remote_by_task.get("explanation", 0)),
        "course_tagger_cache_hits": int(hit_by_task.get("course_tagger", 0)),
        "student_profile_cache_hits": int(hit_by_task.get("student_profile", 0)),
        "teacher_scorer_cache_hits": int(hit_by_task.get("teacher_scorer", 0)),
        "explanation_cache_hits": int(hit_by_task.get("explanation", 0)),
        "fallback_count": int(fallback_count),
        "remote_by_model": dict(remote_by_model),
        "cache_hit_by_model": dict(hit_by_model),
        "teacher_backend": dict(teacher_backend),
        "teacher_models": dict(teacher_models),
        "manifest_mode": manifest.get("mode", ""),
        "sample_max_users": manifest.get("sample_max_users", ""),
        "data_hash": manifest.get("data_hash", ""),
        "flash_remote_seen": remote_by_model.get(cheap_model, 0) > 0,
        "flash_cache_hit_seen": hit_by_model.get(cheap_model, 0) > 0,
    }


def write_api_usage_summary(config: dict[str, Any], mode: str = "unknown") -> dict[str, Any]:
    """Write global API usage summary, CSV/Markdown table, and machine-readable JSON."""
    reports = ensure_dir(project_path(config, "reports_dir"))
    tables = ensure_dir(reports / "tables")
    summary = summarize_api_usage(config, mode)
    (reports / "api_usage_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    table_rows = [
        {"name": "remote_llm_calls", "value": summary["remote_llm_calls"]},
        {"name": "llm_cache_hits", "value": summary["llm_cache_hits"]},
        {"name": "cheap_model_remote_calls", "value": summary["cheap_model_remote_calls"]},
        {"name": "cheap_model_cache_hits", "value": summary["cheap_model_cache_hits"]},
        {"name": "strong_model_remote_calls", "value": summary["strong_model_remote_calls"]},
        {"name": "strong_model_cache_hits", "value": summary["strong_model_cache_hits"]},
        {"name": "teacher_scorer_remote_calls", "value": summary["teacher_scorer_remote_calls"]},
        {"name": "student_profile_remote_calls", "value": summary["student_profile_remote_calls"]},
        {"name": "course_tagger_remote_calls", "value": summary["course_tagger_remote_calls"]},
        {"name": "explanation_remote_calls", "value": summary["explanation_remote_calls"]},
        {"name": "embedding_remote_calls", "value": summary["embedding_remote_calls"]},
        {"name": "fallback_count", "value": summary["fallback_count"]},
    ]
    table = pd.DataFrame(table_rows)
    table.to_csv(tables / "table_api_usage.csv", index=False, encoding="utf-8")
    (tables / "table_api_usage.md").write_text(table.to_markdown(index=False) + "\n", encoding="utf-8")

    lines = [
        "# API Usage Summary",
        "",
        f"- mode: `{mode}`",
        f"- scope: `{summary['scope']}`",
        f"- cheap_model: `{summary['cheap_model']}`",
        f"- strong_model: `{summary['strong_model']}`",
        f"- embedding_model: `{summary['embedding_model']}`",
        f"- LLM remote API calls: `{summary['remote_llm_calls']}`",
        f"- LLM cache hits: `{summary['llm_cache_hits']}`",
        f"- LLM cache misses: `{summary['llm_cache_misses']}`",
        f"- cheap_model remote calls: `{summary['cheap_model_remote_calls']}`",
        f"- cheap_model cache hits: `{summary['cheap_model_cache_hits']}`",
        f"- strong_model remote calls: `{summary['strong_model_remote_calls']}`",
        f"- strong_model cache hits: `{summary['strong_model_cache_hits']}`",
        f"- teacher scoring calls: `{summary['teacher_scorer_remote_calls']}`",
        f"- course_tagger calls: `{summary['course_tagger_remote_calls']}`",
        f"- student_profile calls: `{summary['student_profile_remote_calls']}`",
        f"- explanation calls: `{summary['explanation_remote_calls']}`",
        f"- embedding calls: `{summary['embedding_remote_calls']}`",
        f"- fallback count: `{summary['fallback_count']}`",
        f"- remote teacher scoring records: `{summary['teacher_scoring_remote_records']}`",
        f"- heuristic teacher scoring records: `{summary['teacher_scoring_heuristic_records']}`",
        f"- qwen3.6-flash real remote calls: `{summary['remote_by_model'].get(summary['cheap_model'], 0)}`",
        f"- qwen3.6-flash cache hits: `{summary['cache_hit_by_model'].get(summary['cheap_model'], 0)}`",
        f"- qwen3.6-plus calls: `{summary['remote_by_model'].get('qwen3.6-plus', 0)}`",
        f"- qwen3.6-plus-2026-04-02 calls: `{summary['remote_by_model'].get('qwen3.6-plus-2026-04-02', 0)}`",
        f"- current chart source: `global history from llm_cache/api_call_log/embedding_cache/teacher_scores, not a single script BudgetManager report`",
        "",
    ]
    if summary["flash_remote_seen"]:
        lines.append("- qwen3.6-flash has been called remotely in historical cached runs.")
    elif summary["flash_cache_hit_seen"]:
        lines.append("- qwen3.6-flash appears as cache hits, but this summary found no new remote qwen3.6-flash calls in llm_cache.")
    else:
        lines.append("- qwen3.6-flash was not observed in the current global cache/log files.")
    (reports / "api_usage_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
