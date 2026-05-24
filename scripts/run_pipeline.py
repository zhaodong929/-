"""Run the LLM-SKGRec build, train, and report pipeline."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import os
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.data.inspect import locate_mooccube
from src.llm.budget import BudgetManager
from src.llm.model_router import ModelRouter
from src.reporting.api_usage import write_api_usage_summary as write_global_api_usage_summary
from src.utils.io import dump_json, ensure_dir, load_json


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--clean", action="store_true", help="Clear generated artifacts, reports, and processed files.")
    parser.add_argument("--clean-cache", action="store_true", help="Also delete API caches in data/interim.")
    parser.add_argument("--preserve-cache", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--budget-calls", type=int, default=0)
    parser.add_argument("--budget-embedding-calls", type=int, default=0)
    parser.add_argument("--budget-teacher-calls", type=int, default=0)
    parser.add_argument("--budget-minutes", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--generate-report", action="store_true", help="Generate figures, case studies, final Markdown report, and HTML dashboard after the run.")
    parser.add_argument("--build-llm-assets", action="store_true", help="Run cheap LLM asset generation in modes where it is not enabled by default.")
    parser.add_argument("--skip-llm-assets", action="store_true", help="Do not run build_llm_assets even in modes where it would normally run.")
    parser.add_argument("--asset-scope", choices=["none", "course_tags", "student_profiles", "all"], default="none")
    parser.add_argument("--sample-frac", type=float, default=0.33)
    parser.add_argument("--sample-max-users", type=int, default=10000)
    parser.add_argument("--sample-seed", type=int, default=2026)
    parser.add_argument("--sample-strategy", choices=["stratified_user", "balanced_stratified_user"], default="stratified_user")
    return parser.parse_args()


def run(script: str, *args: str) -> None:
    """Run one checked Python script."""
    command = [sys.executable, str(ROOT / "scripts" / script), *args]
    print("RUN", " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True)


def clean_generated(config: dict) -> None:
    """Remove only configured generated directories under this workspace."""
    allowed_keys = ("artifacts_dir", "reports_dir", "processed_dir")
    for key in allowed_keys:
        target = project_path(config, key).resolve()
        if ROOT.resolve() not in target.parents or target.name not in {"artifacts", "reports", "processed"}:
            raise RuntimeError(f"Refusing to clean unexpected path: {target}")
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)


def clean_api_cache(config: dict) -> None:
    """Delete API caches only when explicitly requested."""
    cache_paths = [
        project_path(config, "llm_cache"),
        project_path(config, "embedding_cache"),
        project_path(config, "interim_dir") / "student_profile.json",
        project_path(config, "interim_dir") / "course_tags.json",
        project_path(config, "interim_dir") / "teacher_scores.jsonl",
    ]
    for path in cache_paths:
        if path.exists():
            path.unlink()


def raw_data_hash(config: dict) -> str:
    """Hash raw dataset metadata for run provenance without reading multi-GB content."""
    raw_root = locate_mooccube(config["paths"]["raw_search_roots"], ROOT)
    digest = hashlib.sha256()
    for path in sorted(item for item in raw_root.rglob("*") if item.is_file()):
        relative = path.relative_to(raw_root).as_posix()
        stat = path.stat()
        digest.update(f"{relative}|{stat.st_size}|{stat.st_mtime_ns}\n".encode("utf-8"))
    return digest.hexdigest()


def write_manifest(config: dict, mode: str) -> None:
    """Write run provenance into artifacts."""
    artifacts = ensure_dir(project_path(config, "artifacts_dir"))
    embedding_meta = load_json(artifacts / "embedding_backend.json", {})
    backend = embedding_meta.get("backend", "unbuilt")
    router = ModelRouter(config)
    manifest = {
        "mode": mode,
        "data_hash": raw_data_hash(config),
        "embedding_backend": backend,
        "llm_model": config["llm"]["model"],
        "cheap_model": router.cheap_model,
        "strong_model": router.strong_model,
        "embedding_model": config["embedding"]["model"],
        "llm_provider": config["llm"]["provider"],
        "embedding_provider": config["embedding"]["provider"],
        "fallback_used": not str(backend).startswith(f"{config['embedding']['provider']}:{config['embedding']['model']}"),
        "embedding_dim": int(embedding_meta.get("features", 0) or 0),
        "torch_available": bool(importlib.util.find_spec("torch")),
        "sklearn_available": bool(importlib.util.find_spec("sklearn")),
        "llm_api_enabled": bool(next((os.getenv(name) for name in ("DASHSCOPE_API_KEY", "ALIYUN_API_KEY", "ALIYUN_DASHSCOPE_API_KEY") if os.getenv(name)), "")),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    sampling = load_json(project_path(config, "reports_dir") / "sampling_report.json", {})
    if mode in {"paper_subset", "sampled_full"} or sampling:
        manifest.update(
            {
                "sampled_mode": mode in {"paper_subset", "sampled_full"},
                "sample_strategy": sampling.get("sample_strategy", config.get("run", {}).get("sample_strategy", "")),
                "sample_frac": sampling.get("sample_frac", config.get("run", {}).get("sample_frac", 0.33)),
                "sample_max_users": sampling.get("sample_max_users", config.get("run", {}).get("sample_max_users", 10000)),
                "sample_seed": sampling.get("sample_seed", config.get("run", {}).get("sample_seed", 2026)),
                "keep_all_courses": sampling.get("keep_all_courses", True),
                "keep_all_course_kg": sampling.get("keep_all_course_kg", True),
                "raw_users": sampling.get("raw_users", 0),
                "sampled_users": sampling.get("sampled_users", 0),
                "raw_interactions": sampling.get("raw_interactions", 0),
                "sampled_interactions": sampling.get("sampled_interactions", 0),
                "raw_courses": sampling.get("raw_courses", 0),
                "retained_courses": sampling.get("retained_courses", 0),
                "train_interactions": sampling.get("train_interactions", 0),
                "valid_interactions": sampling.get("valid_interactions", 0),
                "test_interactions": sampling.get("test_interactions", 0),
            }
        )
    dump_json(manifest, artifacts / "run_manifest.json")


def write_api_usage_summary(config: dict, mode: str) -> None:
    """Summarize API usage from cache and teacher score files."""
    write_global_api_usage_summary(config, mode)
    return
    reports = ensure_dir(project_path(config, "reports_dir"))
    interim = project_path(config, "interim_dir")
    manifest = load_json(project_path(config, "artifacts_dir") / "run_manifest.json", {})
    llm_rows = []
    for line in (project_path(config, "llm_cache").read_text(encoding="utf-8").splitlines() if project_path(config, "llm_cache").exists() else []):
        if line.strip():
            try:
                llm_rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    embedding_rows = []
    for line in (project_path(config, "embedding_cache").read_text(encoding="utf-8").splitlines() if project_path(config, "embedding_cache").exists() else []):
        if line.strip():
            try:
                embedding_rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    teacher_rows = []
    teacher_path = interim / "teacher_scores.jsonl"
    for line in (teacher_path.read_text(encoding="utf-8").splitlines() if teacher_path.exists() else []):
        if line.strip():
            try:
                teacher_rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    remote_teacher = sum(1 for row in teacher_rows if row.get("teacher_backend") == "remote_llm_teacher")
    heuristic_teacher = sum(1 for row in teacher_rows if row.get("teacher_backend") == "heuristic_teacher")
    cheap_model = manifest.get("cheap_model", "qwen3.6-flash")
    strong_model = manifest.get("strong_model", "qwen3.6-plus")
    cheap = sum(1 for row in llm_rows if row.get("model_role") == "cheap" or row.get("actual_model") == cheap_model or row.get("model") == cheap_model)
    strong = sum(1 for row in llm_rows if row.get("model_role") == "strong" or row.get("actual_model") == strong_model or row.get("model") == strong_model)
    fallback = sum(1 for row in llm_rows if row.get("fallback_used")) + (1 if manifest.get("fallback_used") else 0)
    lines = [
        "# API Usage Summary",
        "",
        f"- mode: `{mode}`",
        f"- embedding 调用次数: `{len(embedding_rows)}`",
        "- embedding cache hit: `not separately logged`",
        f"- embedding cache miss: `{len(embedding_rows)}`",
        f"- LLM 调用次数: `{len(llm_rows)}`",
        f"- cheap_model 调用次数: `{cheap}`",
        f"- strong_model 调用次数: `{strong}`",
        f"- teacher scoring 调用次数: `{len(teacher_rows)}`",
        f"- remote teacher scoring 数量: `{remote_teacher}`",
        f"- heuristic teacher scoring 数量: `{heuristic_teacher}`",
        f"- explanation 调用次数: `{sum(1 for row in llm_rows if row.get('task_type') == 'explanation')}`",
        f"- fallback 次数: `{fallback}`",
        "- 总运行时长: `see command wall time`",
        "- stop_reason: ``",
        "- graceful_stopped: `False`",
        f"- 是否完成 api_quick: `{mode == 'api_quick'}`",
        f"- 是否完成 algorithm_full: `{mode == 'algorithm_full'}`",
        f"- 是否完成 llm_teacher_subset: `{mode == 'llm_teacher_subset'}`",
        f"- 是否完成 full: `{mode == 'full'}`",
        f"- 是否完成 paper_subset: `{mode == 'paper_subset'}`",
        f"- 是否完成 sampled_full: `{mode == 'sampled_full'}`",
        "",
    ]
    if mode == "api_quick":
        lines.append("本结果仅用于 API smoke test，不作为论文最终实验。")
    elif mode in {"paper_subset", "sampled_full"}:
        lines.append("本实验使用 paper_subset / sampled_full 分层用户抽样模式，保留全量课程与课程知识图谱，但不是全量 199,199 用户实验。")
    elif mode == "algorithm_full":
        lines.append("本实验使用全量数据训练推荐模型，但 LLM teacher 使用 hybrid 策略。")
    elif mode == "llm_teacher_subset":
        lines.append("本实验用于验证 qwen3.6-plus teacher distillation 的边际效果。")
    elif mode == "full":
        lines.append("本实验为论文最终候选结果，需结合 manifest、消融、冷启动和 API 统计共同检查。")
    (reports / "api_usage_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def ensure_full_remote_config(config: dict, mode: str) -> None:
    """Fail full experiments early when required remote backends are not configured."""
    if mode != "full":
        return
    key = next((os.getenv(name) for name in ("DASHSCOPE_API_KEY", "ALIYUN_API_KEY", "ALIYUN_DASHSCOPE_API_KEY") if os.getenv(name)), "")
    if not key:
        raise RuntimeError("full mode requires DASHSCOPE_API_KEY, ALIYUN_API_KEY, or ALIYUN_DASHSCOPE_API_KEY.")


def ensure_budget(args: argparse.Namespace) -> None:
    """Refuse full without explicit budget."""
    if args.mode == "full" and not (args.budget_calls or args.budget_teacher_calls or args.budget_minutes):
        raise RuntimeError("full mode requires explicit --budget-calls, --budget-teacher-calls, or --budget-minutes.")


def api_enabled() -> bool:
    """Whether a DashScope key is visible to this process."""
    return bool(next((os.getenv(name) for name in ("DASHSCOPE_API_KEY", "ALIYUN_API_KEY", "ALIYUN_DASHSCOPE_API_KEY") if os.getenv(name)), ""))


def budget_args(args: argparse.Namespace) -> tuple[str, ...]:
    """Return common budget CLI args for child scripts."""
    values: list[str] = []
    if args.budget_calls:
        values += ["--budget-calls", str(args.budget_calls)]
    if args.budget_embedding_calls:
        values += ["--budget-embedding-calls", str(args.budget_embedding_calls)]
    return tuple(values)


def dry_run_estimate(config: dict, args: argparse.Namespace) -> None:
    """Estimate API calls without executing remote APIs."""
    processed = project_path(config, "processed_dir")
    reports = ensure_dir(project_path(config, "reports_dir"))
    course_count = 0
    user_count = 0
    if (processed / "courses.csv").exists():
        import pandas as pd

        course_count = len(pd.read_csv(processed / "courses.csv"))
    else:
        course_count = int(config.get("run", config.get("quick", {})).get("max_courses", 0) or 0)
    if (processed / "students.csv").exists():
        import pandas as pd

        user_count = len(pd.read_csv(processed / "students.csv"))
    else:
        user_count = int(config.get("run", config.get("quick", {})).get("max_users", 0) or 0)
    teacher_users = int(config.get("run", {}).get("teacher_score_users", args.budget_teacher_calls or 0) or 0)
    lines = [
        "# API Dry Run Estimate",
        "",
        f"- mode: `{args.mode}`",
        f"- estimated embedding calls: `{course_count}`",
        f"- estimated course tagging LLM calls: `{max(1, (course_count + 7) // 8) if course_count else 0}`",
        f"- estimated student profile LLM calls: `{user_count}`",
        f"- estimated teacher scoring LLM calls: `{teacher_users}`",
        f"- budget LLM calls: `{args.budget_calls}`",
        f"- budget embedding calls: `{args.budget_embedding_calls}`",
        f"- budget teacher calls: `{args.budget_teacher_calls}`",
        f"- sample strategy: `{args.sample_strategy}`",
        f"- sample max users: `{args.sample_max_users}`",
    ]
    (reports / "api_dry_run_estimate.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def run_common_algorithm(args: argparse.Namespace, config_path: str, mode: str, include_llm_assets: bool, asset_scope: str = "all") -> None:
    """Run shared non-destructive algorithm stages."""
    common = ("--config", config_path)
    run("inspect_mooccube.py", *common)
    sample_args = ()
    if mode in {"paper_subset", "sampled_full"}:
        sample_args = (
            "--sample-frac", str(args.sample_frac),
            "--sample-max-users", str(args.sample_max_users),
            "--sample-seed", str(args.sample_seed),
            "--sample-strategy", args.sample_strategy,
        )
    run("build_processed_data.py", "--mode", mode, *sample_args, *common)
    if include_llm_assets and asset_scope != "none":
        if asset_scope in {"all", "course_tags"}:
            run("build_llm_assets.py", "--mode", mode, "--asset", "course_tags", "--model-role", "cheap", "--resume" if args.resume else "--no-resume", *budget_args(args), *common)
        if asset_scope in {"all", "student_profiles"}:
            profile_args = ("--user-scope", "cold_eval", "--max-users", "300") if mode in {"paper_subset", "sampled_full"} else ()
            run("build_llm_assets.py", "--mode", mode, "--asset", "student_profiles", "--model-role", "cheap", *profile_args, "--resume" if args.resume else "--no-resume", *budget_args(args), *common)
    run("apply_llm_assets.py", "--mode", mode, *common)
    run("train_baselines.py", "--mode", mode, *common)
    embedding_budget = ("--budget-embedding-calls", str(args.budget_embedding_calls)) if args.budget_embedding_calls else ()
    run("build_embeddings.py", "--mode", mode, *common, *embedding_budget)
    run("train_lightgcn.py", "--mode", mode, *common)
    run("build_kg.py", *common)
    run("train_contrastive.py", "--mode", mode, *common)


def main() -> None:
    """Execute staged quick or full workflow."""
    args = parse_args()
    config = load_config(args.config)
    config["run"] = config.get(args.mode, config.get("quick" if args.mode == "api_quick" else "full", {}))
    if args.mode in {"paper_subset", "sampled_full"}:
        config["run"].update(
            {
                "sample_frac": args.sample_frac,
                "sample_max_users": args.sample_max_users,
                "sample_seed": args.sample_seed,
                "sample_strategy": args.sample_strategy,
            }
        )
    ensure_full_remote_config(config, args.mode)
    ensure_budget(args)
    if args.dry_run:
        dry_run_estimate(config, args)
        return
    if args.clean:
        clean_generated(config)
    if args.clean_cache:
        clean_api_cache(config)
    common = ("--config", args.config)
    if args.mode == "llm_teacher_subset":
        run("build_teacher_scores.py", "--mode", "llm_teacher_subset", "--teacher-policy", "hybrid", *budget_args(args), *common)
        write_manifest(config, args.mode)
        write_api_usage_summary(config, args.mode)
        return
    include_assets = (args.mode in {"api_quick", "quick", "full"} or args.build_llm_assets) and not args.skip_llm_assets
    asset_scope = args.asset_scope if args.build_llm_assets else "all"
    child_mode = "api_quick" if args.mode == "api_quick" else "algorithm_full" if args.mode in {"algorithm_full", "full"} else args.mode
    run_common_algorithm(args, args.config, child_mode, include_assets, asset_scope)
    if args.mode in {"api_quick", "full"}:
        run("build_teacher_scores.py", "--mode", child_mode, "--teacher-policy", "hybrid", *budget_args(args), *common)
    run("train_reranker.py", "--mode", child_mode, "--teacher-policy", "hybrid", *common)
    run("evaluate_all.py", "--mode", child_mode, *common)
    if args.mode == "full":
        run("run_ablation.py", "--mode", child_mode, *common)
        run("run_cold_start.py", "--mode", child_mode, *common)
    run("init_db.py", *common)
    write_manifest(config, args.mode)
    write_api_usage_summary(config, args.mode)
    if args.generate_report:
        run("generate_visual_reports.py", "--mode", args.mode, *common)
        run("generate_case_studies.py", "--mode", args.mode, "--num-cases", "5", *common)
        run("generate_final_report.py", "--mode", args.mode, *common)
    print(f"Pipeline finished in {args.mode} mode.")


if __name__ == "__main__":
    main()
