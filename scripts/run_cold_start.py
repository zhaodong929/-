"""Evaluate cold-start user groups."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_all import profile_text_for_user, semantic_recommend
from src.config import load_config, mode_config, project_path
from src.evaluation.cold_start import cold_start_groups
from src.evaluation.evaluator import evaluate_ranker
from src.models.lightgcn import LightGCNRecommender
from src.models.llm_skgrec import LLMSKGRec
from src.models.reranker import FeatureBuilder
from src.llm.profile_generator import offline_profile
from src.utils.io import ensure_dir, load_pickle, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    return parser.parse_args()


def run_cold_start(config: dict) -> pd.DataFrame:
    """Evaluate Recall/NDCG/MRR at 10 by history group."""
    processed, artifacts, reports = project_path(config, "processed_dir"), project_path(config, "artifacts_dir"), ensure_dir(project_path(config, "reports_dir"))
    train, test, courses = read_frame(processed / "train.csv"), read_frame(processed / "test.csv"), read_frame(processed / "courses.csv")
    full = LLMSKGRec.from_paths(processed, artifacts)
    builder = full.builder
    rankers = {
        "Popularity": load_pickle(artifacts / "popularity.pkl").recommend,
        "Semantic Embedding": lambda user, k: semantic_recommend(builder, user, k),
        "LightGCN": LightGCNRecommender.from_artifacts(artifacts).recommend,
        "LLM-SKGRec": lambda user, k: full.recommend_ids(user, k, profile_text_for_user(builder, user)),
    }
    frames = []
    for group, subset in cold_start_groups(train, test).items():
        if subset.empty:
            continue
        for model, ranker in rankers.items():
            result = evaluate_ranker(model, ranker, subset, set(courses["course_id"].astype(str)), [10])
            result["group"] = group
            frames.append(result[["group", "model", "recall", "ndcg", "mrr"]])
    rng = np.random.default_rng(int(config["project"]["seed"]))
    users = np.array(sorted(test["student_id"].astype(str).unique()))
    simulated_users = sorted(rng.choice(users, size=min(300, len(users)), replace=False).tolist()) if len(users) else []
    simulated_test = test[test["student_id"].astype(str).isin(simulated_users)].copy()
    zero_profiles: dict[str, str] = {}
    for user_id in simulated_users:
        history_titles = [
            builder.course_lookup[item].get("course_name", item)
            for item in builder.history.get(user_id, [])
            if item in builder.course_lookup
        ]
        zero_profiles[user_id] = json.dumps(
            offline_profile({"interests": ",".join(history_titles[:5]), "career_goal": "模拟冷启动目标"}, []),
            ensure_ascii=False,
        )
        builder.history[f"sim_zero:{user_id}"] = []

    def zero_semantic(user_id: str, top_k: int):
        synthetic = f"sim_zero:{user_id}"
        vector = builder.profile_vector(synthetic, zero_profiles[user_id])
        return builder.vector_index.search(vector[None, :], top_k)[0]

    zero_popularity = load_pickle(artifacts / "popularity.pkl")
    zero_graph = LightGCNRecommender.from_artifacts(artifacts)
    zero_rankers = {
        "Popularity": lambda user, k: zero_popularity.recommend(f"sim_zero:{user}", k),
        "Semantic Embedding": zero_semantic,
        "LightGCN": lambda user, k: zero_graph.recommend(f"sim_zero:{user}", k),
        "LLM-SKGRec": lambda user, k: full.recommend_ids(f"sim_zero:{user}", k, zero_profiles[user]),
    }
    if not simulated_test.empty:
        for model, ranker in zero_rankers.items():
            result = evaluate_ranker(model, ranker, simulated_test, set(courses["course_id"].astype(str)), [10])
            result["group"] = "simulated_zero_history"
            frames.append(result[["group", "model", "recall", "ndcg", "mrr"]])
    results = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["group", "model", "recall", "ndcg", "mrr"])
    write_frame(results, reports / "cold_start_results.csv")
    analysis = [
        "# 冷启动分析",
        "",
        "- 纯协同过滤依赖历史邻居与共学边；历史交互为零或极少时图分数区分度不足。",
        "- LLM 画像与课程语义可把兴趣、职业目标和文本知识点直接放入召回查询，补充历史行为缺口。",
        "- 语义与结构对齐让课程语义表示靠近协同行为表示，冷启动时语义召回的候选更容易进入结构排序空间。",
        "- `observed_zero_or_one` 是训练历史至多一条的观察分组，不等于严格零历史。",
        "- `simulated_zero_history` 会为测试用户建立无历史 synthetic user；由于 MOOCCube 无真实兴趣字段，本报告用训练课程标题构造模拟兴趣文本，属于模拟冷启动。",
        "- quick 结果仅用于 smoke test；fallback backend 不代表最终实验。",
        "- 最终论文结果需要安装 torch、scikit-learn、sentence-transformers 后 full 运行。",
    ]
    (reports / "cold_start_analysis.md").write_text("\n".join(analysis) + "\n", encoding="utf-8")
    return results


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    print(run_cold_start(mode_config(load_config(args.config), args.mode)).to_string(index=False))


if __name__ == "__main__":
    main()
