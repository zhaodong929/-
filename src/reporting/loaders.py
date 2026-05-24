"""Load experiment artifacts for report generation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import project_path
from src.utils.io import ensure_dir, load_json


def report_dirs(config: dict[str, Any]) -> dict[str, Path]:
    """Create and return standard reporting directories."""
    reports = ensure_dir(project_path(config, "reports_dir"))
    return {
        "reports": reports,
        "figures": ensure_dir(reports / "figures"),
        "tables": ensure_dir(reports / "tables"),
        "cases": ensure_dir(reports / "cases"),
    }


def read_csv_optional(path: str | Path) -> tuple[pd.DataFrame, str | None]:
    """Read a CSV if present, otherwise return an empty frame and a reason."""
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(), f"缺少输入文件 `{path.as_posix()}`"
    try:
        return pd.read_csv(path), None
    except Exception as exc:  # pragma: no cover - defensive reporting
        return pd.DataFrame(), f"读取 `{path.as_posix()}` 失败：{exc}"


def load_main_results(config: dict[str, Any]) -> tuple[pd.DataFrame, list[str]]:
    """Load baseline and LLM-SKGRec result CSV files."""
    reports = project_path(config, "reports_dir")
    frames = []
    missing = []
    for name in ("baseline_results.csv", "llm_skgrec_results.csv"):
        frame, reason = read_csv_optional(reports / name)
        if reason:
            missing.append(reason)
        elif not frame.empty:
            frames.append(frame)
    if not frames:
        return pd.DataFrame(), missing
    data = pd.concat(frames, ignore_index=True)
    if "model" in data and "k" in data:
        data = data.drop_duplicates(["model", "k"], keep="last")
    return data, missing


def load_manifest(config: dict[str, Any]) -> dict[str, Any]:
    """Load artifacts/run_manifest.json."""
    return load_json(project_path(config, "artifacts_dir") / "run_manifest.json", {})


def load_api_usage(config: dict[str, Any]) -> dict[str, Any]:
    """Parse reports/api_usage_summary.md into a lightweight dict."""
    path = project_path(config, "reports_dir") / "api_usage_summary.md"
    values: dict[str, Any] = {"raw_text": ""}
    if not path.exists():
        values["missing_reason"] = f"缺少输入文件 `{path.as_posix()}`"
        return values
    text = path.read_text(encoding="utf-8", errors="replace")
    values["raw_text"] = text
    for line in text.splitlines():
        match = re.match(r"-\s*([^:]+):\s*`?([^`]+)`?", line.strip())
        if not match:
            continue
        key = match.group(1).strip()
        raw = match.group(2).strip()
        parsed: Any = raw
        if raw.lower() in {"true", "false"}:
            parsed = raw.lower() == "true"
        else:
            try:
                parsed = int(raw)
            except ValueError:
                try:
                    parsed = float(raw)
                except ValueError:
                    parsed = raw
        values[key] = parsed
    return values


def iter_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Read a JSONL file while skipping malformed rows."""
    path = Path(path)
    rows = []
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


def load_teacher_scores(config: dict[str, Any]) -> pd.DataFrame:
    """Flatten teacher_scores.jsonl to one row per candidate score."""
    rows = []
    for record in iter_jsonl(project_path(config, "interim_dir") / "teacher_scores.jsonl"):
        backend = record.get("teacher_backend", "unknown")
        model = record.get("model", "")
        model_role = record.get("model_role", "")
        student_id = str(record.get("student_id", ""))
        scores = record.get("scores")
        if isinstance(scores, list):
            for item in scores:
                if isinstance(item, dict):
                    rows.append(
                        {
                            "student_id": student_id,
                            "course_id": str(item.get("course_id", "")),
                            "teacher_score": float(item.get("score", 0) or 0),
                            "teacher_backend": backend,
                            "model": model,
                            "model_role": model_role,
                        }
                    )
        elif record.get("course_id"):
            rows.append(
                {
                    "student_id": student_id,
                    "course_id": str(record.get("course_id")),
                    "teacher_score": float(record.get("teacher_score", record.get("score", 0)) or 0),
                    "teacher_backend": backend,
                    "model": model,
                    "model_role": model_role,
                }
            )
    return pd.DataFrame(rows)


def load_data_stats(config: dict[str, Any]) -> dict[str, Any]:
    """Collect dataset, split, and KG counts from processed files."""
    processed = project_path(config, "processed_dir")
    stats: dict[str, Any] = {}
    for name, key in [
        ("courses.csv", "courses"),
        ("students.csv", "students"),
        ("interactions.csv", "interactions"),
        ("train.csv", "train"),
        ("valid.csv", "valid"),
        ("test.csv", "test"),
        ("kg_edges.csv", "kg_edges"),
    ]:
        frame, _ = read_csv_optional(processed / name)
        stats[key] = len(frame)
        if key == "kg_edges" and not frame.empty and "relation" in frame:
            stats["concept_prerequisite_edges"] = int(frame["relation"].astype(str).str.contains("prerequisite").sum())
    return stats


def metric_column(frame: pd.DataFrame, metric: str) -> str | None:
    """Return an available column matching a metric name."""
    metric = metric.lower().replace("@10", "").replace("@k", "")
    candidates = [metric, metric.replace("hitrate", "hit_rate"), metric.replace("conceptcoverage", "concept_coverage")]
    lower = {col.lower(): col for col in frame.columns}
    for name in candidates:
        if name in lower:
            return lower[name]
    return None


def k_slice(frame: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    """Return rows at K when the frame has a k column."""
    if frame.empty:
        return frame
    if "k" in frame.columns:
        subset = frame[frame["k"].astype(str) == str(k)].copy()
        return subset if not subset.empty else frame.copy()
    return frame.copy()

