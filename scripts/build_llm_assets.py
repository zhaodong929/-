"""Build stored offline/API profiles and course tags."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.llm.budget import BudgetManager
from src.llm.client import LLMClient
from src.llm.course_tagger import batch_tag_courses, build_course_tags
from src.llm.model_router import ModelRouter
from src.llm.profile_generator import build_student_profiles
from src.reporting.api_usage import write_api_usage_summary
from src.utils.io import read_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--asset", choices=["all", "course_tags", "student_profiles"], default="all")
    parser.add_argument("--user-scope", choices=["all", "cold_eval", "sample", "demo"], default="all")
    parser.add_argument("--max-users", type=int, default=0)
    parser.add_argument("--max-courses", type=int, default=0)
    parser.add_argument("--model-role", choices=["cheap", "strong"], default="")
    parser.add_argument("--model-name", default="")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--budget-calls", type=int, default=0)
    parser.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def main() -> None:
    """Build JSON assets."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    processed, artifacts, interim = project_path(config, "processed_dir"), project_path(config, "artifacts_dir"), project_path(config, "interim_dir")
    budget = BudgetManager(max_llm_calls=args.budget_calls or int(config.get("api_budget", {}).get("default_max_llm_calls", 100)))
    router = ModelRouter(config, args.model_role or None, args.model_name or None)
    profile_route = router.resolve("student_profile")
    tag_route = router.resolve("course_tagger")
    client = LLMClient(
        project_path(config, "llm_cache"),
        profile_route.model_name,
        config["llm"]["base_url"],
        config["llm"]["provider"],
        bool(config["llm"].get("enable_thinking", True)),
        strict=config.get("mode") == "full",
        model_role=profile_route.model_role,
        task_type="student_profile",
        budget=budget,
    )
    tag_client = LLMClient(
        project_path(config, "llm_cache"),
        tag_route.model_name,
        config["llm"]["base_url"],
        config["llm"]["provider"],
        bool(config["llm"].get("enable_thinking", True)),
        strict=config.get("mode") == "full",
        model_role=tag_route.model_role,
        task_type="course_tagger",
        budget=budget,
    )
    strong_route = router.resolve("teacher_scorer", "strong")
    strong_client = LLMClient(
        project_path(config, "llm_cache"),
        strong_route.model_name,
        config["llm"]["base_url"],
        config["llm"]["provider"],
        bool(config["llm"].get("enable_thinking", True)),
        model_role="strong",
        task_type="course_tagger",
        budget=budget,
    )
    profiles, tags = {}, {}
    if args.asset in {"all", "student_profiles"}:
        profiles = build_student_profiles(
            read_frame(processed / "students.csv"),
            read_frame(processed / "train.csv"),
            read_frame(processed / "courses.csv"),
            interim / "student_profile.json",
            client,
            max_users=args.max_users,
            resume=args.resume,
            user_scope=args.user_scope,
        )
    if args.asset in {"all", "course_tags"}:
        result = batch_tag_courses(
            read_frame(processed / "courses.csv"),
            interim / "course_tags.json",
            tag_client,
            strong_client,
            batch_size=args.batch_size,
            max_courses=args.max_courses,
            resume=args.resume,
        )
        tags = result["tags"]
        summary = result["summary"]
        lines = [
            "# Course Tagging Summary",
            "",
            f"- 总课程数: `{len(read_frame(processed / 'courses.csv'))}`",
            f"- 已处理课程数: `{len(tags)}`",
            f"- cheap_llm 数量: `{summary.get('cheap_llm', 0)}`",
            f"- strong_llm 数量: `{summary.get('strong_llm', 0)}`",
            f"- rule_fallback 数量: `{summary.get('rule_fallback', 0)}`",
            f"- cache hit 数量: `{summary.get('cache_hit', 0)}`",
            f"- API 调用次数: `{summary.get('api_calls', 0)}`",
        ]
        (project_path(config, "reports_dir") / "course_tagging_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    budget.write_report(project_path(config, "reports_dir") / "api_usage_budget_last.md", args.mode)
    write_api_usage_summary(config, args.mode)
    print(f"Profiles: {len(profiles)}; course tags: {len(tags)}")


if __name__ == "__main__":
    main()
