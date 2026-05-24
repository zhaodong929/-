"""Build distillation teacher scores for recalled candidates."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.llm.budget import BudgetManager
from src.llm.client import LLMClient
from src.llm.model_router import ModelRouter
from src.llm.teacher_scorer import build_teacher_scores
from src.models.reranker import FeatureBuilder
from src.reporting.api_usage import write_api_usage_summary


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--max-users", type=int, default=0)
    parser.add_argument("--top-n", type=int, default=0)
    parser.add_argument("--batch-candidates", type=int, default=10)
    parser.add_argument("--teacher-scope", choices=["train_sample", "cold_eval", "all", "reranker_train_overlap"], default="train_sample")
    parser.add_argument("--model-role", choices=["cheap", "strong"], default="strong")
    parser.add_argument("--model-name", default="")
    parser.add_argument("--budget-calls", type=int, default=0)
    parser.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--teacher-policy", choices=["remote_only", "heuristic_only", "hybrid"], default="hybrid")
    return parser.parse_args()


def main() -> None:
    """Build score JSONL."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    router = ModelRouter(config, args.model_role, args.model_name or None)
    route = router.resolve("teacher_scorer")
    budget = BudgetManager(
        max_llm_calls=args.budget_calls or int(config.get("api_budget", {}).get("default_max_llm_calls", 100)),
        max_teacher_calls=args.budget_calls or int(config.get("api_budget", {}).get("default_max_teacher_calls", 100)),
    )
    client = LLMClient(
        project_path(config, "llm_cache"),
        route.model_name,
        config["llm"]["base_url"],
        config["llm"]["provider"],
        bool(config["llm"].get("enable_thinking", True)),
        strict=config.get("mode") == "full",
        model_role=route.model_role,
        task_type="teacher_scorer",
        budget=budget,
    )
    count = build_teacher_scores(
        FeatureBuilder(project_path(config, "processed_dir"), project_path(config, "artifacts_dir")),
        project_path(config, "interim_dir") / "teacher_scores.jsonl",
        int(args.top_n or config["run"].get("teacher_score_top_n", config["recall"]["candidate_top_n"])),
        client,
        int(args.max_users or config["run"].get("teacher_score_users", 0)),
        args.teacher_policy,
        args.teacher_scope,
        int(config["project"]["seed"]),
    )
    budget.write_report(project_path(config, "reports_dir") / "api_usage_budget_last.md", args.mode, {"remote_teacher_samples": count})
    write_api_usage_summary(config, args.mode)
    print(f"New teacher score records: {count}")


if __name__ == "__main__":
    main()
