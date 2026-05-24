"""Run LLM-SKGRec module ablation comparisons."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.data.negative_sampling import NegativeSampler
from src.evaluation.diversity import categorical_vectors
from src.evaluation.evaluator import evaluate_ranker
from scripts.evaluate_all import profile_text_for_user
from src.models.llm_skgrec import LLMSKGRec
from src.models.reranker import DistilledReranker, FEATURE_NAMES
from src.utils.io import ensure_dir, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    return parser.parse_args()


def run_ablation(config: dict) -> pd.DataFrame:
    """Evaluate eight configured ablations."""
    processed, artifacts, reports = project_path(config, "processed_dir"), project_path(config, "artifacts_dir"), ensure_dir(project_path(config, "reports_dir"))
    courses, test = read_frame(processed / "courses.csv"), read_frame(processed / "test.csv")
    model = LLMSKGRec.from_paths(processed, artifacts)
    no_kd_model = fit_no_kd_model(config, model, processed)
    variants = {
        "Full LLM-SKGRec": {"description": "all modules enabled"},
        "w/o LLM Profile": {"without_profile": True, "description": "empty profile text; history-average semantic vector is used"},
        "w/o KG": {"use_kg": False, "description": "KG scalar features are zeroed"},
        "w/o Contrastive": {"use_contrastive": False, "description": "aligned semantic history component is disabled"},
        "w/o Teacher Distillation": {"no_kd": True, "description": "reranker trained with kd_lambda=0"},
        "w/o Prereq / Concept Constraint": {"use_prereq": False, "description": "final prerequisite/concept downweighting is disabled"},
        "Semantic Only": {
            "semantic_only": True,
            "use_kg": False,
            "use_prereq": False,
            "use_graph_recall": False,
            "description": "semantic recall and semantic score only, with popularity fill if needed",
        },
        "Graph Only": {
            "graph_only": True,
            "use_kg": False,
            "use_prereq": False,
            "use_semantic_recall": False,
            "description": "LightGCN recall and graph score only, with popularity fill if needed",
        },
    }
    (reports / "ablation_config.json").write_text(json.dumps(variants, ensure_ascii=False, indent=2), encoding="utf-8")
    vectors = categorical_vectors(dict(zip(courses["course_id"].astype(str), courses["category"].astype(str))))
    frames = []
    for label, kwargs in variants.items():
        current_model = no_kd_model if kwargs.get("no_kd") else model
        frames.append(
            evaluate_ranker(
                label,
                lambda user, k, values=kwargs, active_model=current_model: active_model.recommend_ids(
                    user,
                    k,
                    "" if values.get("without_profile") else profile_text_for_user(active_model.builder, user),
                    **{key: value for key, value in values.items() if key not in {"without_profile", "no_kd", "description"}},
                ),
                test,
                set(courses["course_id"].astype(str)),
                [10],
                vectors,
            )
        )
    results = pd.concat(frames, ignore_index=True)
    write_frame(results, reports / "ablation_results.csv")
    ordered = results.sort_values("ndcg", ascending=False)
    full = float(results[results["model"] == "Full LLM-SKGRec"].iloc[0]["ndcg"])
    no_kd = float(results[results["model"] == "w/o Teacher Distillation"].iloc[0]["ndcg"])
    worst = ordered.iloc[-1]
    text = [
        "# 消融实验分析",
        "",
        f"- 当前 Full LLM-SKGRec 的 NDCG@10 为 `{full:.6f}`。",
        f"- 当前下降最明显的变体是 `{worst['model']}`，NDCG@10 为 `{float(worst['ndcg']):.6f}`。",
        "- LLM 画像在冷启动时把专业、兴趣、目标和少量历史转成查询文本，能减少纯行为向量为空或稀疏的问题。",
        "- KG 概念关系提供课程衔接与类别约束，能把相关但不合理的跳跃课程降权。",
        f"- 蒸馏与无 KD reranker 的 NDCG@10 差值为 `{full - no_kd:.6f}`；quick 采样下若差值为负，说明启发式教师未在该 smoke split 上带来收益，不能把它写成最终结论。",
        "- 教师蒸馏的工程作用是把教师监督压进轻量 reranker，在线默认不逐候选调用大模型。",
        "- `w/o Contrastive` 禁用 aligned semantic history 分量，仅保留未对齐语义查询与图特征。",
        "- quick 结果仅用于 smoke test；fallback backend 不代表最终实验。",
        "- 最终论文结果需要安装 torch、scikit-learn、sentence-transformers 后 full 运行。",
    ]
    (reports / "ablation_analysis.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return results


def fit_no_kd_model(config: dict, model: LLMSKGRec, processed: Path) -> LLMSKGRec:
    """Fit same reranker structure without teacher distillation."""
    train = read_frame(processed / "train.csv")
    courses = read_frame(processed / "courses.csv")
    positives = train[["student_id", "course_id"]].copy()
    positives["label"] = 1
    valid = read_frame(processed / "valid.csv")
    test = read_frame(processed / "test.csv")
    all_positive = pd.concat([train, valid, test], ignore_index=True)
    sampler = NegativeSampler(train, courses["course_id"].astype(str), int(config["project"]["seed"]), all_positive=all_positive)
    labeled = pd.concat([positives, sampler.training_negatives(positives, int(config["models"]["negative_per_positive"]))], ignore_index=True)
    feature_rows, labels = [], []
    for row in tqdm(labeled.itertuples(index=False), total=len(labeled), desc="ablation no-kd", leave=False):
        values = model.builder.feature_dict(str(row.student_id), str(row.course_id))
        values["teacher_score"] = 0.0
        feature_rows.append([values[name] for name in FEATURE_NAMES])
        labels.append(float(row.label))
    reranker = DistilledReranker(0.0, int(config["project"]["seed"]))
    reranker.fit(
        np.asarray(feature_rows),
        np.asarray(labels),
        np.zeros(len(labels), dtype=np.float32),
        int(config["run"]["epochs"]),
        int(config["models"]["batch_size"]),
    )
    return LLMSKGRec(model.builder, reranker, {})


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    print(run_ablation(mode_config(load_config(args.config), args.mode)).to_string(index=False))


if __name__ == "__main__":
    main()
