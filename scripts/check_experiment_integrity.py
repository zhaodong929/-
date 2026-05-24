"""Check split, manifest, and baseline provenance before reusing results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.utils.io import ensure_dir, load_json, read_frame
from scripts.evaluate_all import split_signature


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="paper_subset")
    parser.add_argument("--sample-max-users", type=int, default=0)
    parser.add_argument("--sample-strategy", default="")
    parser.add_argument("--sample-seed", type=int, default=0)
    return parser.parse_args()


def check_integrity(config: dict) -> dict:
    """Return experiment integrity information for the active processed split."""
    processed = project_path(config, "processed_dir")
    reports = ensure_dir(project_path(config, "reports_dir"))
    artifacts = project_path(config, "artifacts_dir")
    train = read_frame(processed / "train.csv")
    valid = read_frame(processed / "valid.csv")
    test = read_frame(processed / "test.csv")
    signature = split_signature(config, train, valid, test)
    manifest = load_json(artifacts / "run_manifest.json", {})
    sampling = load_json(reports / "sampling_report.json", {})
    baseline_meta = load_json(reports / "baseline_results_meta.json", {})
    baseline_path = reports / "baseline_results.csv"

    baseline_keys = ["mode", "sample_seed", "sample_max_users", "train_interactions", "valid_interactions", "test_interactions"]
    if baseline_meta.get("data_hash"):
        baseline_keys += ["data_hash", "split_signature"]
    baseline_mismatches = [key for key in baseline_keys if str(baseline_meta.get(key)) != str(signature.get(key))]
    manifest_mismatches = [
        key
        for key, current in {
            "mode": config.get("mode", ""),
            "data_hash": manifest.get("data_hash", ""),
            "sample_max_users": sampling.get("sample_max_users", manifest.get("sample_max_users", "")),
            "train_interactions": len(train),
            "valid_interactions": len(valid),
            "test_interactions": len(test),
        }.items()
        if key in {"mode", "train_interactions", "valid_interactions", "test_interactions"} and str(manifest.get(key)) != str(current)
    ]
    sampled_users = int(sampling.get("sampled_users", manifest.get("sampled_users", test["student_id"].nunique())))
    sample_max_users = int(sampling.get("sample_max_users", manifest.get("sample_max_users", 0)) or 0)
    subset_label = "unknown"
    if config.get("mode") in {"paper_subset", "sampled_full"}:
        if sample_max_users <= 2000 or sampled_users <= 2500:
            subset_label = "tuning subset (2000 users)"
        elif sample_max_users >= 10000 or sampled_users >= 9000:
            subset_label = "paper main subset (10000 users)"
        else:
            subset_label = "intermediate sampled subset"
    baseline_reusable = baseline_path.exists() and bool(baseline_meta) and not baseline_mismatches
    manifest_consistent = not manifest_mismatches
    return {
        "mode": config.get("mode", ""),
        "data_hash": signature.get("data_hash", ""),
        "sample_max_users": sample_max_users,
        "sample_strategy": sampling.get("sample_strategy", manifest.get("sample_strategy", "")),
        "sampled_users": sampled_users,
        "subset_label": subset_label,
        "train_interactions": len(train),
        "valid_interactions": len(valid),
        "test_interactions": len(test),
        "train_users": train["student_id"].nunique(),
        "test_users": test["student_id"].nunique(),
        "split_signature": signature["split_signature"],
        "baseline_reusable": baseline_reusable,
        "baseline_mismatches": baseline_mismatches,
        "manifest_consistent": manifest_consistent,
        "manifest_mismatches": manifest_mismatches,
        "baseline_meta": baseline_meta,
        "manifest_mode": manifest.get("mode", ""),
        "manifest_sample_max_users": manifest.get("sample_max_users", ""),
        "baseline_path_exists": baseline_path.exists(),
    }


def write_report(config: dict) -> Path:
    """Write reports/experiment_integrity_check.md and JSON details."""
    reports = ensure_dir(project_path(config, "reports_dir"))
    result = check_integrity(config)
    (reports / "experiment_integrity_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    warning = ""
    if not result["baseline_reusable"]:
        warning = "WARNING: baseline results are not reusable for the current processed split."
    elif not result["manifest_consistent"]:
        warning = "WARNING: manifest and processed split counts are inconsistent."
    else:
        warning = "OK: baseline results are reusable for the current processed split."
    lines = [
        "# Experiment Integrity Check",
        "",
        f"- mode: `{result['mode']}`",
        f"- data_hash: `{result['data_hash']}`",
        f"- sample_max_users: `{result['sample_max_users']}`",
        f"- sample_strategy: `{result['sample_strategy']}`",
        f"- sampled_users: `{result['sampled_users']}`",
        f"- subset_label: `{result['subset_label']}`",
        f"- train/valid/test interactions: `{result['train_interactions']}` / `{result['valid_interactions']}` / `{result['test_interactions']}`",
        f"- train_users: `{result['train_users']}`",
        f"- test_users: `{result['test_users']}`",
        f"- split_signature: `{result['split_signature']}`",
        f"- baseline_path_exists: `{result['baseline_path_exists']}`",
        f"- baseline_reusable: `{result['baseline_reusable']}`",
        f"- baseline_mismatches: `{', '.join(result['baseline_mismatches']) or 'none'}`",
        f"- manifest_consistent: `{result['manifest_consistent']}`",
        f"- manifest_mismatches: `{', '.join(result['manifest_mismatches']) or 'none'}`",
        "",
        f"**{warning}**",
        "",
    ]
    if result["subset_label"].startswith("tuning"):
        lines.append("当前结果是 2000 用户 tuning subset 调参验证，不能写成 10000 用户 paper_subset 主实验。")
    elif result["subset_label"].startswith("paper main"):
        lines.append("当前结果是 10000 用户 paper_subset 主实验候选，可在论文中使用，但必须说明分层抽样策略。")
    if not result["baseline_reusable"]:
        lines.append("检测到 baseline 与当前 processed 数据划分不一致或缺少 provenance，禁止复用 baseline。")
    (reports / "experiment_integrity_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return reports / "experiment_integrity_check.md"


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    if args.sample_max_users:
        config["run"]["sample_max_users"] = args.sample_max_users
    if args.sample_strategy:
        config["run"]["sample_strategy"] = args.sample_strategy
    if args.sample_seed:
        config["run"]["sample_seed"] = args.sample_seed
    path = write_report(config)
    result = load_json(path.with_suffix(".json"), {})
    print(path)
    print(f"baseline_reusable={result.get('baseline_reusable')}")
    print(f"subset_label={result.get('subset_label')}")


if __name__ == "__main__":
    main()
