"""Search for reusable paper_subset baseline artifacts."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import sys
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.utils.io import ensure_dir


REQUIRED_BASELINES = {"Popularity", "ItemCF", "BPR-MF", "LightGCN", "Semantic Embedding", "LightGCN + Semantic"}


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["paper_subset", "sampled_full"], default="paper_subset")
    parser.add_argument("--sample-max-users", type=int, default=10000)
    parser.add_argument("--sample-strategy", default="stratified_user")
    parser.add_argument("--sample-seed", type=int, default=2026)
    return parser.parse_args()


def _load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return {}


def _parse_markdown_numbers(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    values: dict[str, Any] = {}
    patterns = {
        "sample_max_users": r"sample_max_users[:：]\s*`?([0-9]+)",
        "sample_strategy": r"sample_strategy[:：]\s*`?([A-Za-z_]+)",
        "sample_seed": r"sample_seed[:：]\s*`?([0-9]+)",
        "sampled_users": r"sampled_users[:：]\s*`?([0-9]+)",
        "train_interactions": r"train(?: interactions)?[:：]\s*`?([0-9]+)",
        "valid_interactions": r"valid(?: interactions)?[:：]\s*`?([0-9]+)",
        "test_interactions": r"test(?: interactions)?[:：]\s*`?([0-9]+)",
        "retained_courses": r"retained_courses[:：]\s*`?([0-9]+)",
        "data_hash": r"data_hash[:：]\s*`?([0-9a-f]{16,})",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            raw = match.group(1)
            values[key] = int(raw) if raw.isdigit() else raw
    return values


def _csv_models(path: Path) -> set[str]:
    try:
        frame = pd.read_csv(path)
    except Exception:
        return set()
    return set(frame["model"].astype(str)) if "model" in frame else set()


def _candidate_context(path: Path) -> dict[str, Any]:
    """Collect nearby manifest/sampling/result context for one baseline CSV."""
    directory = path.parent
    context: dict[str, Any] = {"baseline_path": str(path), "models": sorted(_csv_models(path))}
    for candidate in [directory / "run_manifest.json", directory / "sampling_report.json", directory / "baseline_results_meta.json"]:
        if candidate.exists():
            context.update({k: v for k, v in _load_json(candidate).items() if k not in context or context.get(k) in {"", 0, None}})
    for pattern in ("run_manifest*.json", "sampling_report*.json", "sampling_report*.md", "final_full_report*.md"):
        for candidate in directory.glob(pattern):
            if candidate.suffix == ".json":
                values = _load_json(candidate)
            else:
                values = _parse_markdown_numbers(candidate)
            for key, value in values.items():
                context.setdefault(key, value)
            context.setdefault("evidence_files", [])
            context["evidence_files"].append(str(candidate))
    sibling_llm = directory / "llm_skgrec_results.csv"
    if sibling_llm.exists():
        context["llm_results_path"] = str(sibling_llm)
        context["models"] = sorted(set(context["models"]) | _csv_models(sibling_llm))
    return context


def _risk(context: dict[str, Any], target: dict[str, Any], current_hash: str = "") -> tuple[str, bool, list[str]]:
    reasons: list[str] = []
    hash_matches = bool(context.get("data_hash") and current_hash and str(context.get("data_hash")) == str(current_hash))
    if context.get("data_hash") and current_hash and not hash_matches:
        reasons.append("data_hash mismatch")
    exact_fields = ["sample_max_users", "sample_strategy", "sample_seed", "sampled_users", "train_interactions", "valid_interactions", "test_interactions", "retained_courses"]
    missing = [field for field in exact_fields if str(context.get(field, "")) == ""]
    mismatches = [field for field in exact_fields if str(context.get(field, "")) != "" and str(context.get(field)) != str(target[field])]
    models = set(context.get("models", []))
    missing_models = sorted(REQUIRED_BASELINES - models)
    if missing_models:
        reasons.append(f"missing models: {', '.join(missing_models)}")
    if mismatches:
        reasons.append(f"field mismatch: {', '.join(mismatches)}")
    if hash_matches and not mismatches and not missing_models and not missing:
        return "safe", True, reasons
    if not mismatches and not missing_models and not missing:
        return "safe", True, reasons
    if not mismatches and not missing_models:
        return "weak", False, [*reasons, f"missing provenance fields: {', '.join(missing)}"]
    return "unsafe", False, reasons


def find_candidates(config: dict, target: dict[str, Any]) -> list[dict[str, Any]]:
    """Find baseline CSVs and classify reuse risk."""
    current_manifest = _load_json(project_path(config, "artifacts_dir") / "run_manifest.json")
    current_hash = str(current_manifest.get("data_hash", ""))
    search_roots = [
        ROOT / "reports",
        ROOT / "reports" / "archive",
        ROOT / "reports" / "runs",
        ROOT / "artifacts",
        ROOT / "artifacts" / "archive",
        ROOT / "outputs",
        ROOT / "data" / "processed",
        ROOT,
    ]
    paths: set[Path] = set()
    for root in search_roots:
        if root.exists():
            paths.update(root.rglob("baseline_results*.csv"))
    rows = []
    for path in sorted(paths):
        context = _candidate_context(path)
        risk, reusable, reasons = _risk(context, target, current_hash)
        context["reuse_risk"] = risk
        context["can_reuse"] = reusable
        context["reasons"] = reasons
        rows.append(context)
    return rows


def write_report(config: dict, args: argparse.Namespace) -> Path:
    """Write artifact search report and JSON."""
    reports = ensure_dir(project_path(config, "reports_dir"))
    target = {
        "mode": args.mode,
        "sample_max_users": args.sample_max_users,
        "sample_strategy": args.sample_strategy,
        "sample_seed": args.sample_seed,
        "sampled_users": args.sample_max_users,
        "train_interactions": 19622,
        "valid_interactions": 4790,
        "test_interactions": 10000,
        "retained_courses": 706,
    }
    candidates = find_candidates(config, target)
    (reports / "baseline_artifact_search_report.json").write_text(json.dumps({"target": target, "candidates": candidates}, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Baseline Artifact Search Report", "", "## Target", ""]
    lines += [f"- {key}: `{value}`" for key, value in target.items()]
    lines += ["", "## Candidates", ""]
    if not candidates:
        lines.append("- No baseline_results*.csv candidates found.")
    for item in candidates:
        lines += [
            f"### {item.get('baseline_path')}",
            f"- data_hash: `{item.get('data_hash', '')}`",
            f"- sample_max_users: `{item.get('sample_max_users', '')}`",
            f"- sample_strategy: `{item.get('sample_strategy', '')}`",
            f"- sample_seed: `{item.get('sample_seed', '')}`",
            f"- sampled_users: `{item.get('sampled_users', '')}`",
            f"- train/valid/test: `{item.get('train_interactions', '')}` / `{item.get('valid_interactions', '')}` / `{item.get('test_interactions', '')}`",
            f"- retained_courses: `{item.get('retained_courses', '')}`",
            f"- models: `{', '.join(item.get('models', []))}`",
            f"- can_reuse: `{item.get('can_reuse')}`",
            f"- reuse_risk: `{item.get('reuse_risk')}`",
            f"- reasons: `{'; '.join(item.get('reasons', [])) or 'none'}`",
            "",
        ]
    safe = [item for item in candidates if item.get("can_reuse")]
    lines += ["## Decision", ""]
    if safe:
        lines.append(f"- Found reusable 10000 paper_subset baseline: `{safe[0].get('baseline_path')}`.")
    else:
        lines.append("- No safe reusable 10000 paper_subset baseline was found. Do not reuse the current 2000 tuning baseline for the 10000 main experiment.")
    path = reports / "baseline_artifact_search_report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    path = write_report(config, args)
    print(path)


if __name__ == "__main__":
    main()
