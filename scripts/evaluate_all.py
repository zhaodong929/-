"""Evaluate baselines, semantic variants, and LLM-SKGRec."""

from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.evaluation.diversity import categorical_vectors
from src.evaluation.evaluator import evaluate_ranker
from src.evaluation.metrics import mrr_at_k, ndcg_at_k, recall_at_k
from src.evaluation.prereq_metrics import concept_coverage_at_k
from src.llm.profile_generator import offline_profile
from src.llm.teacher_scorer import teacher_backend_counts
from src.models.bpr_mf import BPRMFRecommender
from src.models.lightgcn import LightGCNRecommender
from src.models.llm_skgrec import LLMSKGRec
from src.models.reranker import FeatureBuilder
from src.utils.io import dump_json, ensure_dir, load_json, load_pickle, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--eval-user-scope", choices=["all", "sample", "cold_eval", "warm"], default="all")
    parser.add_argument("--eval-max-users", type=int, default=0)
    parser.add_argument("--eval-seed", type=int, default=2026)
    parser.add_argument("--reranker-fusion", choices=["none", "validate"], default="validate")
    parser.add_argument("--base-score", choices=["lightgcn_semantic", "lightgcn_semantic_kg"], default="lightgcn_semantic_kg")
    parser.add_argument("--reuse-baselines", action="store_true")
    parser.add_argument("--only-methods", default="", help="Comma-separated method ids, e.g. llm_skgrec,safe_fusion_llm_skgrec")
    parser.add_argument("--skip-baseline-training", action="store_true")
    return parser.parse_args()


def ids_only(rows):
    """Extract evaluator id-score tuples."""
    return [(row[0], float(row[1])) for row in rows]


def semantic_recommend(builder: FeatureBuilder, student_id: str, top_k: int, llm_profile: bool = False):
    """Semantic baseline with history average or offline profile text."""
    profile_text = ""
    if llm_profile:
        courses = [builder.course_lookup[item] for item in builder.history.get(student_id, []) if item in builder.course_lookup]
        profile_text = json.dumps(offline_profile({}, courses), ensure_ascii=False)
    vector = builder.profile_vector(student_id, profile_text)
    seen = set(builder.history.get(student_id, []))
    return [(item, score) for item, score in builder.vector_index.search(vector[None, :], top_k + len(seen))[0] if item not in seen][:top_k]


def hybrid_recommend(builder: FeatureBuilder, student_id: str, top_k: int):
    """Untrained semantic + graph fusion baseline."""
    rows = []
    for item in builder.candidate_ids(student_id, top_n=max(top_k * 2, 30)):
        values = builder.feature_dict(student_id, item)
        rows.append((item, 0.55 * values["semantic_score"] + 0.45 * values["graph_score"]))
    return sorted(rows, key=lambda row: (-row[1], row[0]))[:top_k]


def kg_component(values: dict[str, float]) -> float:
    """Bounded KG-course-reasonableness component for safe fusion."""
    return float(
        0.30 * values.get("prereq_score", 0.0)
        + 0.20 * values.get("popularity", 0.0)
        + 0.20 * values.get("tag_overlap", 0.0)
        + 0.15 * values.get("category_match", 0.0)
        + 0.15 * values.get("difficulty_match", 0.0)
    )


def fusion_base_score(values: dict[str, float], semantic_weight: float = 0.55, kg_weight: float = 0.0, base_score_name: str = "lightgcn_semantic_kg") -> float:
    """Compute tunable LightGCN+Semantic(+KG) base score."""
    semantic_graph = semantic_weight * values.get("semantic_score", 0.0) + (1.0 - semantic_weight) * values.get("graph_score", 0.0)
    if base_score_name != "lightgcn_semantic_kg":
        return float(semantic_graph)
    kg_weight = float(np.clip(kg_weight, 0.0, 0.8))
    return float((1.0 - kg_weight) * semantic_graph + kg_weight * kg_component(values))


def fusion_recommend(
    model: LLMSKGRec,
    builder: FeatureBuilder,
    student_id: str,
    top_k: int,
    beta: float,
    profile_text: str = "",
    semantic_weight: float = 0.55,
    kg_weight: float = 0.0,
    base_score_name: str = "lightgcn_semantic_kg",
):
    """Blend MLP reranker probability with a validated LightGCN+Semantic(+KG) base score."""
    rows = []
    for item in builder.candidate_ids(student_id, "", top_n=max(top_k * 6, 60)):
        base_values = builder.feature_dict(student_id, item, "")
        mlp_values = builder.feature_dict(student_id, item, profile_text)
        base_score = fusion_base_score(base_values, semantic_weight, kg_weight, base_score_name)
        if model.reranker is not None:
            import numpy as np
            from src.models.reranker import FEATURE_NAMES

            mlp_score = float(model.reranker.predict_proba(np.asarray([[mlp_values[name] for name in FEATURE_NAMES]], dtype=np.float32))[0])
        else:
            mlp_score = base_score
        score = beta * mlp_score + (1.0 - beta) * base_score
        rows.append((item, float(score)))
    return sorted(rows, key=lambda row: (-row[1], row[0]))[:top_k]


def profile_text_for_user(builder: FeatureBuilder, student_id: str) -> str:
    """Build offline profile query text for an observed student."""
    stored = builder.student_profiles.get(str(student_id), "")
    if stored and stored != "{}":
        return stored
    history = [builder.course_lookup[item] for item in builder.history.get(student_id, []) if item in builder.course_lookup]
    return json.dumps(offline_profile({}, history), ensure_ascii=False)


def concept_metric(builder: FeatureBuilder, recommend, test: pd.DataFrame) -> float:
    """Compute concept support for top-10 outputs."""
    rankings = {str(user): [item for item, _ in recommend(str(user), 10)] for user in test["student_id"].astype(str).unique()}
    history_concepts = {}
    for user, history in builder.history.items():
        history_concepts[user] = set().union(*(builder.graph_features.concepts.get(item, set()) for item in history)) if history else set()
    return concept_coverage_at_k(rankings, history_concepts, builder.graph_features.concepts, 10)


def _precompute_fusion_candidates(full: LLMSKGRec, builder: FeatureBuilder, users: list[str], top_n: int = 60) -> dict[str, list[dict]]:
    """Precompute validation candidate feature scores once for fast fusion search."""
    from src.models.reranker import FEATURE_NAMES

    cache: dict[str, list[dict]] = {}
    for user_id in users:
        profile_text = profile_text_for_user(builder, user_id)
        rows = []
        for course_id in builder.candidate_ids(user_id, "", top_n=top_n):
            base_values = builder.feature_dict(user_id, course_id, "")
            mlp_values = builder.feature_dict(user_id, course_id, profile_text)
            if full.reranker is not None:
                mlp_score = float(full.reranker.predict_proba(np.asarray([[mlp_values[name] for name in FEATURE_NAMES]], dtype=np.float32))[0])
            else:
                mlp_score = fusion_base_score(base_values)
            rows.append(
                {
                    "course_id": course_id,
                    "semantic_score": base_values["semantic_score"],
                    "graph_score": base_values["graph_score"],
                    "kg_score": kg_component(base_values),
                    "mlp_score": mlp_score,
                }
            )
        cache[user_id] = rows
    return cache


def _evaluate_fusion_config(precomputed: dict[str, list[dict]], relevant: dict[str, set[str]], config: dict, k: int = 10) -> dict[str, float]:
    """Evaluate one fusion configuration on precomputed candidate rows."""
    recalls, ndcgs, mrrs = [], [], []
    for user_id, truth in relevant.items():
        scored = []
        semantic_weight = float(config["semantic_weight"])
        kg_weight = float(config["kg_weight"])
        beta = float(config["beta"])
        for row in precomputed.get(user_id, []):
            semantic_graph = semantic_weight * row["semantic_score"] + (1.0 - semantic_weight) * row["graph_score"]
            base = (1.0 - kg_weight) * semantic_graph + kg_weight * row["kg_score"]
            score = beta * row["mlp_score"] + (1.0 - beta) * base
            scored.append((row["course_id"], score))
        ranked = [item for item, _ in sorted(scored, key=lambda value: (-value[1], value[0]))[:k]]
        recalls.append(recall_at_k(ranked, truth, k))
        ndcgs.append(ndcg_at_k(ranked, truth, k))
        mrrs.append(mrr_at_k(ranked, truth, k))
    return {
        "validation_recall10": float(np.mean(recalls)) if recalls else 0.0,
        "validation_ndcg10": float(np.mean(ndcgs)) if ndcgs else 0.0,
        "validation_mrr10": float(np.mean(mrrs)) if mrrs else 0.0,
    }


def select_fusion_config(full: LLMSKGRec, builder: FeatureBuilder, valid: pd.DataFrame, reports: Path, base_score_name: str = "lightgcn_semantic_kg") -> dict[str, float]:
    """Jointly search semantic/graph/KG base weights and MLP fusion beta on validation NDCG@10."""
    default = {"beta": 0.0, "semantic_weight": 0.55, "kg_weight": 0.0, "base_score_name": base_score_name}
    if valid.empty:
        return default
    relevant = {str(user): set(group["course_id"].astype(str)) for user, group in valid.groupby("student_id")}
    precomputed = _precompute_fusion_candidates(full, builder, sorted(relevant), 60)
    semantic_weights = sorted(set([round(index / 10, 1) for index in range(11)] + [0.55]))
    kg_weights = [0.0] if base_score_name != "lightgcn_semantic_kg" else [round(index / 10, 1) for index in range(6)]
    betas = [round(index / 10, 1) for index in range(11)]
    rows = []
    for semantic_weight in semantic_weights:
        for kg_weight in kg_weights:
            for beta in betas:
                params = {
                    "beta": beta,
                    "semantic_weight": semantic_weight,
                    "kg_weight": kg_weight,
                    "base_score_name": base_score_name,
                }
                metrics = _evaluate_fusion_config(precomputed, relevant, params, 10)
                metrics["validation_objective"] = (
                    metrics["validation_ndcg10"]
                    + metrics["validation_recall10"]
                    + 0.10 * metrics["validation_mrr10"]
                )
                rows.append({**params, **metrics})
    frame = pd.DataFrame(rows)
    write_frame(frame, reports / "reranker_fusion_validation.csv")
    best = frame.sort_values(["validation_recall10", "validation_ndcg10", "validation_mrr10"], ascending=False).iloc[0]
    selected = {
        "beta": float(best["beta"]),
        "semantic_weight": float(best["semantic_weight"]),
        "kg_weight": float(best["kg_weight"]),
        "base_score_name": base_score_name,
        "validation_ndcg10": float(best["validation_ndcg10"]),
        "validation_recall10": float(best["validation_recall10"]),
        "validation_mrr10": float(best["validation_mrr10"]),
        "validation_objective": float(best["validation_objective"]),
    }
    dump_json(selected, reports / "reranker_fusion_config.json")
    return selected


def _sample_eval_test(test: pd.DataFrame, train: pd.DataFrame, reports: Path, scope: str, max_users: int, seed: int) -> pd.DataFrame:
    """Optionally sample test users inside the current processed split."""
    if test.empty or (scope == "all" and max_users <= 0):
        return test
    counts = train.groupby("student_id").size().to_dict() if not train.empty else {}
    users = sorted(test["student_id"].astype(str).unique())
    if scope == "cold_eval":
        users = [user for user in users if int(counts.get(user, 0)) <= 3]
    elif scope == "warm":
        users = [user for user in users if int(counts.get(user, 0)) > 10]
    rng = pd.Series(users).sample(n=min(max_users, len(users)), random_state=seed).tolist() if max_users > 0 and len(users) > max_users else users
    subset = test[test["student_id"].astype(str).isin(set(rng))].copy()
    lines = [
        "# Evaluation Sampling Report",
        "",
        f"- eval_user_scope: `{scope}`",
        f"- eval_max_users: `{max_users}`",
        f"- eval_seed: `{seed}`",
        f"- original_test_users: `{test['student_id'].nunique()}`",
        f"- evaluated_test_users: `{subset['student_id'].nunique()}`",
        f"- original_test_interactions: `{len(test)}`",
        f"- evaluated_test_interactions: `{len(subset)}`",
    ]
    (reports / "evaluation_sampling_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return subset


def split_signature(config: dict, train: pd.DataFrame, valid: pd.DataFrame, test: pd.DataFrame) -> dict:
    """Build a stable signature for baseline reuse."""
    manifest = load_json(project_path(config, "artifacts_dir") / "run_manifest.json", {})
    payload = {
        "mode": config.get("mode", ""),
        "data_hash": manifest.get("data_hash", ""),
        "sample_seed": manifest.get("sample_seed", config.get("run", {}).get("sample_seed", "")),
        "sample_max_users": manifest.get("sample_max_users", config.get("run", {}).get("sample_max_users", "")),
        "train_interactions": int(len(train)),
        "valid_interactions": int(len(valid)),
        "test_interactions": int(len(test)),
        "train_users": int(train["student_id"].nunique()) if "student_id" in train else 0,
        "test_users": int(test["student_id"].nunique()) if "student_id" in test else 0,
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    payload["split_signature"] = digest
    return payload


def load_reusable_baselines(reports: Path, signature: dict) -> tuple[pd.DataFrame | None, str]:
    """Load baseline results only when provenance matches the active split."""
    baseline_path = reports / "baseline_results.csv"
    meta_path = reports / "baseline_results_meta.json"
    if not baseline_path.exists() or not meta_path.exists():
        return None, "baseline_results.csv or baseline_results_meta.json missing"
    meta = load_json(meta_path, {})
    keys = ["mode", "sample_seed", "sample_max_users", "train_interactions", "valid_interactions", "test_interactions"]
    if meta.get("data_hash"):
        keys += ["data_hash", "split_signature"]
    mismatches = [key for key in keys if str(meta.get(key)) != str(signature.get(key))]
    if mismatches:
        return None, f"baseline reuse forbidden; provenance mismatch: {', '.join(mismatches)}"
    return read_frame(baseline_path), "baseline results reused from previous paper_subset run"


def write_baseline_meta(reports: Path, signature: dict, reused: bool, note: str) -> None:
    """Persist baseline provenance for future reuse."""
    payload = dict(signature)
    payload["reused"] = bool(reused)
    payload["note"] = note
    dump_json(payload, reports / "baseline_results_meta.json")


def evaluate_all(
    config: dict,
    eval_user_scope: str = "all",
    eval_max_users: int = 0,
    eval_seed: int = 2026,
    reranker_fusion: str = "validate",
    base_score: str = "lightgcn_semantic",
    reuse_baselines: bool = False,
    only_methods: str = "",
    skip_baseline_training: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run shared-split comparisons and generate Chinese summary."""
    processed, artifacts, reports = project_path(config, "processed_dir"), project_path(config, "artifacts_dir"), ensure_dir(project_path(config, "reports_dir"))
    courses, train, valid, test = (read_frame(processed / name) for name in ("courses.csv", "train.csv", "valid.csv", "test.csv"))
    test = _sample_eval_test(test, train, reports, eval_user_scope, eval_max_users, eval_seed)
    signature = split_signature(config, train, valid, test)
    course_ids = courses["course_id"].astype(str).tolist()
    vectors = categorical_vectors(dict(zip(courses["course_id"].astype(str), courses["category"].astype(str))))
    builder = FeatureBuilder(processed, artifacts)
    baseline, baseline_note = (None, "")
    if reuse_baselines or skip_baseline_training:
        baseline, baseline_note = load_reusable_baselines(reports, signature)
        if baseline is None and skip_baseline_training:
            raise RuntimeError(f"Cannot skip baseline training: {baseline_note}")
        if baseline is None:
            print(f"Warning: {baseline_note}; recomputing baselines.")
    if baseline is None:
        baseline_frames = []
        for label, artifact in (("Popularity", "popularity.pkl"), ("ItemCF", "itemcf.pkl")):
            if (artifacts / artifact).exists():
                model = load_pickle(artifacts / artifact)
                baseline_frames.append(evaluate_ranker(label, model.recommend, test, set(course_ids), config["evaluation"]["ks"], vectors))
        if (artifacts / "bpr_mf.pt").exists():
            baseline_frames.append(evaluate_ranker("BPR-MF", BPRMFRecommender.load(artifacts / "bpr_mf.pt").recommend, test, set(course_ids), config["evaluation"]["ks"], vectors))
        if (artifacts / "lightgcn.pt").exists():
            graph = LightGCNRecommender.from_artifacts(artifacts)
            baseline_frames.append(evaluate_ranker("LightGCN", graph.recommend, test, set(course_ids), config["evaluation"]["ks"], vectors))
        baseline = pd.concat(baseline_frames, ignore_index=True) if baseline_frames else pd.DataFrame()
        write_frame(baseline, reports / "baseline_results.csv")
        baseline_note = "baseline results regenerated in current run"
        write_baseline_meta(reports, signature, False, baseline_note)
    else:
        write_baseline_meta(reports, signature, True, baseline_note)
    full = LLMSKGRec.from_paths(processed, artifacts)
    fusion_config = select_fusion_config(full, builder, valid, reports, base_score) if reranker_fusion == "validate" else {"beta": 1.0, "semantic_weight": 0.55, "kg_weight": 0.0, "base_score_name": base_score}
    rankers = {
        "Semantic Embedding": lambda user, k: semantic_recommend(builder, user, k, False),
        "LLM + Embedding": lambda user, k: semantic_recommend(builder, user, k, True),
        "LightGCN + Semantic": lambda user, k: hybrid_recommend(builder, user, k),
        "LLM-SKGRec": lambda user, k: full.recommend_ids(user, k, profile_text_for_user(builder, user)),
    }
    if reranker_fusion == "validate":
        rankers["Safe-Fusion LLM-SKGRec"] = lambda user, k: fusion_recommend(
            full,
            builder,
            user,
            k,
            float(fusion_config["beta"]),
            profile_text_for_user(builder, user),
            float(fusion_config["semantic_weight"]),
            float(fusion_config["kg_weight"]),
            str(fusion_config["base_score_name"]),
        )
    method_aliases = {
        "semantic_embedding": "Semantic Embedding",
        "llm_embedding": "LLM + Embedding",
        "lightgcn_semantic": "LightGCN + Semantic",
        "llm_skgrec": "LLM-SKGRec",
        "safe_fusion_llm_skgrec": "Safe-Fusion LLM-SKGRec",
    }
    requested = {item.strip() for item in only_methods.split(",") if item.strip()}
    if requested:
        allowed = {method_aliases.get(item, item) for item in requested}
        rankers = {name: ranker for name, ranker in rankers.items() if name in allowed}
        previous_path = reports / "llm_skgrec_results.csv"
        previous = read_frame(previous_path) if previous_path.exists() else pd.DataFrame()
    else:
        previous = pd.DataFrame()
    model_frames = []
    for name, ranker in rankers.items():
        frame = evaluate_ranker(name, ranker, test, set(course_ids), config["evaluation"]["ks"], vectors)
        frame["concept_coverage"] = concept_metric(builder, ranker, test)
        model_frames.append(frame)
    proposed = pd.concat(model_frames, ignore_index=True)
    if requested and not previous.empty:
        replace = set(proposed["model"].astype(str))
        previous = previous[~previous["model"].astype(str).isin(replace)]
        proposed = pd.concat([previous, proposed], ignore_index=True)
    write_frame(proposed, reports / "llm_skgrec_results.csv")
    method_note = {
        "baseline_note": baseline_note,
        "method_results_note": "reranker / teacher / safe fusion results regenerated in current run" if requested else "all proposed method results regenerated in current run",
        "only_methods": sorted(requested),
    }
    dump_json(method_note, reports / "evaluation_reuse_report.json")
    if reranker_fusion == "validate":
        all_for_test = pd.concat([baseline, proposed], ignore_index=True)
        test10 = all_for_test[all_for_test["k"].astype(int) == 10]
        def row_dict(name: str) -> dict:
            subset = test10[test10["model"] == name]
            return subset.iloc[0].to_dict() if not subset.empty else {}
        fusion_report = [
            "# Reranker Fusion Report",
            "",
            f"- best_beta: `{fusion_config['beta']}`",
            f"- best_semantic_weight: `{fusion_config['semantic_weight']}`",
            f"- best_graph_weight: `{1.0 - float(fusion_config['semantic_weight']):.6f}`",
            f"- best_kg_weight: `{fusion_config['kg_weight']}`",
            f"- base_score_name: `{base_score}`",
            f"- validation_ndcg10: `{float(fusion_config.get('validation_ndcg10', 0.0)):.6f}`",
            f"- validation_recall10: `{float(fusion_config.get('validation_recall10', 0.0)):.6f}`",
            f"- validation_mrr10: `{float(fusion_config.get('validation_mrr10', 0.0)):.6f}`",
            f"- validation_objective: `{float(fusion_config.get('validation_objective', 0.0)):.6f}`",
            f"- test_ndcg10: `{row_dict('Safe-Fusion LLM-SKGRec').get('ndcg', 0):.6f}`",
            f"- mlp_only_result: `{json.dumps(row_dict('LLM-SKGRec'), ensure_ascii=False)}`",
            f"- fused_result: `{json.dumps(row_dict('Safe-Fusion LLM-SKGRec'), ensure_ascii=False)}`",
        ]
        (reports / "reranker_fusion_report.md").write_text("\n".join(fusion_report) + "\n", encoding="utf-8")
    sizes = {"courses": len(courses), "train": len(train), "valid": len(valid), "test": len(test)}
    all_results = pd.concat([baseline, proposed], ignore_index=True)
    for metric in ("precision", "recall", "ndcg", "mrr", "hitrate", "coverage", "diversity", "concept_coverage"):
        if metric in all_results.columns:
            all_results[metric] = pd.to_numeric(all_results[metric], errors="coerce").fillna(0.0)
    at10 = all_results[all_results["k"].astype(int) == 10].sort_values("ndcg", ascending=False)
    best = at10.iloc[0] if not at10.empty else None
    def ndcg(name: str) -> float:
        subset = at10[at10["model"] == name]
        return float(subset.iloc[0]["ndcg"]) if not subset.empty else 0.0
    summary = [
        "# 最终实验摘要",
        "",
        f"- 数据规模：课程 {sizes['courses']} 门，训练交互 {sizes['train']}，验证交互 {sizes['valid']}，测试交互 {sizes['test']}。",
        "- 划分策略：优先按时间的用户 leave-one-out；无可用时间时使用固定随机种子的用户内划分。",
        f"- NDCG@10 最优模型：`{best['model']}`，分数 `{float(best['ndcg']):.6f}`。" if best is not None else "- 本次无可评估模型。",
        f"- LLM-SKGRec 相比 LightGCN 的 NDCG@10 差值：`{ndcg('LLM-SKGRec') - ndcg('LightGCN'):.6f}`。",
        f"- LLM-SKGRec 相比 Semantic Embedding 的 NDCG@10 差值：`{ndcg('LLM-SKGRec') - ndcg('Semantic Embedding'):.6f}`。",
        "",
        "## 结果说明",
        "",
        "- 主表中的指标来自当前数据和当前中间产物的真实排名输出。",
        f"- 当前模式 `{config.get('mode', 'unknown')}`：paper_subset/sampled_full 为分层用户抽样论文实验候选；quick/api_quick 仅用于 smoke test。",
        f"- 课程语义编码配置采用 `{config['embedding']['model']}`，cheap 生成任务采用 `{config['llm'].get('cheap_model', 'qwen3.6-flash')}`，strong 教师任务采用 `{config['llm'].get('strong_model', config['llm'].get('model', 'qwen3.6-plus'))}`。",
        "- 语义层补充课程文本匹配，LightGCN 捕获共学结构，KG 特征和 soft concept constraint 改善课程衔接性。",
        f"- 教师缓存来源统计：`{teacher_backend_counts(project_path(config, 'interim_dir') / 'teacher_scores.jsonl')}`。`remote_llm_teacher` 表示 API 教师，`heuristic_teacher` 表示本地启发式教师。",
        "- fallback backend 只用于可运行 smoke test，不代表最终实验 backend。",
        "- paper_subset/sampled_full 结果必须在论文中说明分层抽样策略；full/algorithm_full 才是全量用户规模。",
    ]
    (reports / "final_experiment_summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return baseline, proposed


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    baseline, proposed = evaluate_all(
        mode_config(load_config(args.config), args.mode),
        args.eval_user_scope,
        args.eval_max_users,
        args.eval_seed,
        args.reranker_fusion,
        args.base_score,
        args.reuse_baselines,
        args.only_methods,
        args.skip_baseline_training,
    )
    print(f"Baseline rows: {len(baseline)}; proposed rows: {len(proposed)}")


if __name__ == "__main__":
    main()
