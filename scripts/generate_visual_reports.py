"""Generate thesis-grade experiment figures and summary tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.reporting.loaders import (
    iter_jsonl,
    k_slice,
    load_api_usage,
    load_main_results,
    load_manifest,
    load_teacher_scores,
    read_csv_optional,
    report_dirs,
)
from src.reporting.plots import (
    bar_metric,
    configure_matplotlib,
    embedding_2d,
    grouped_bar,
    heatmap,
    histogram,
    kg_sample,
    line_loss,
    pie_or_bar,
    relative_improvement,
)
from src.reporting.tables import ablation_drop_table, main_result_table, relative_improvement_table, write_table
from src.utils.io import read_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="full")
    return parser.parse_args()


def _record(generated: list[str], missing: list[str], ok: bool, name: str, reason: str) -> None:
    if ok:
        generated.append(name)
    else:
        missing.append(reason)


def _api_counts(api: dict, manifest: dict) -> tuple[dict[str, int], dict[str, int]]:
    cheap = int(api.get("cheap_model 调用次数", api.get("cheap_model 璋冪敤娆℃暟", 0)) or 0)
    strong = int(api.get("strong_model 调用次数", api.get("strong_model 璋冪敤娆℃暟", 0)) or 0)
    embedding = int(api.get("embedding 调用次数", api.get("embedding 璋冪敤娆℃暟", 0)) or 0)
    teacher = int(api.get("teacher scoring 调用次数", api.get("teacher scoring 璋冪敤娆℃暟", 0)) or 0)
    explanation = int(api.get("explanation 调用次数", api.get("explanation 璋冪敤娆℃暟", 0)) or 0)
    fallback = int(api.get("fallback 次数", api.get("fallback 娆℃暟", 0)) or 0)
    return (
        {str(manifest.get("cheap_model", "cheap_model")): cheap, str(manifest.get("strong_model", "strong_model")): strong},
        {
            "embedding": embedding,
            "course_tagger/profile": max(0, cheap - explanation),
            "teacher_scoring": teacher,
            "explanation": explanation,
            "fallback": fallback,
        },
    )


def _api_counts(api: dict, manifest: dict) -> tuple[dict[str, int], dict[str, int]]:
    """Return model/task call counts from the global API usage summary."""
    cheap = int(api.get("cheap_model remote calls", api.get("cheap_model 调用次数", 0)) or 0)
    strong = int(api.get("strong_model remote calls", api.get("strong_model 调用次数", 0)) or 0)
    embedding = int(api.get("embedding calls", api.get("embedding 调用次数", 0)) or 0)
    teacher = int(api.get("teacher scoring calls", api.get("teacher scoring 调用次数", 0)) or 0)
    explanation = int(api.get("explanation calls", api.get("explanation 调用次数", 0)) or 0)
    course_tagger = int(api.get("course_tagger calls", 0) or 0)
    student_profile = int(api.get("student_profile calls", 0) or 0)
    fallback = int(api.get("fallback count", api.get("fallback 次数", 0)) or 0)
    return (
        {str(manifest.get("cheap_model", "cheap_model")): cheap, str(manifest.get("strong_model", "strong_model")): strong},
        {
            "embedding": embedding,
            "course_tagger": course_tagger,
            "student_profile": student_profile,
            "teacher_scoring": teacher,
            "explanation": explanation,
            "fallback": fallback,
        },
    )


def _ensure_recall_trace(config: dict) -> pd.DataFrame:
    """Return recall trace rows, generating a small deterministic trace if absent."""
    trace_path = project_path(config, "interim_dir") / "recall_trace.jsonl"
    rows = iter_jsonl(trace_path)
    if rows:
        return pd.DataFrame(rows)
    try:
        from scripts.evaluate_all import profile_text_for_user
        from src.models.llm_skgrec import LLMSKGRec

        processed = project_path(config, "processed_dir")
        test = read_frame(processed / "test.csv")
        model = LLMSKGRec.from_paths(processed, project_path(config, "artifacts_dir"))
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        with trace_path.open("a", encoding="utf-8") as handle:
            for user_id in sorted(test["student_id"].astype(str).unique())[:50]:
                model.rank(user_id, profile_text_for_user(model.builder, user_id), top_k=10)
        rows = iter_jsonl(trace_path)
    except Exception:
        rows = []
    return pd.DataFrame(rows)


def _plot_recall_sources(config: dict, figures: Path, generated: list[str], missing: list[str]) -> None:
    trace = _ensure_recall_trace(config)
    if trace.empty:
        reason = "由于缺少 recall_trace.jsonl 且无法从当前模型生成，未生成召回来源图。"
        missing.extend([reason] * 3)
        return
    source_counts = {"semantic": 0, "graph": 0, "popularity": 0, "multi_source": 0}
    for row in trace.itertuples(index=False):
        merged = getattr(row, "merged_candidates", []) or []
        if isinstance(merged, str):
            try:
                merged = json.loads(merged)
            except json.JSONDecodeError:
                merged = []
        for item in merged:
            sources = item.get("sources", []) if isinstance(item, dict) else []
            for source in ("semantic", "graph", "popularity"):
                if source in sources:
                    source_counts[source] += 1
            if len(sources) > 1:
                source_counts["multi_source"] += 1
    _record(generated, missing, pie_or_bar(source_counts, figures / "fig_recall_source_ratio", "Recall Source Ratio"), "fig_recall_source_ratio", "召回来源为空，未生成 fig_recall_source_ratio。")
    overlap = {"semantic∩graph": 0, "semantic∩popular": 0, "graph∩popular": 0}
    for row in trace.itertuples(index=False):
        s = set(getattr(row, "semantic_candidates", []) or [])
        g = set(getattr(row, "graph_candidates", []) or [])
        p = set(getattr(row, "popular_candidates", []) or getattr(row, "popularity_candidates", []) or [])
        overlap["semantic∩graph"] += len(s & g)
        overlap["semantic∩popular"] += len(s & p)
        overlap["graph∩popular"] += len(g & p)
    _record(generated, missing, pie_or_bar(overlap, figures / "fig_recall_overlap", "Recall Source Overlap"), "fig_recall_overlap", "召回来源重叠为空，未生成 fig_recall_overlap。")
    stacked = pd.DataFrame([source_counts])
    if not stacked.empty:
        ax = stacked[["semantic", "graph", "popularity"]].plot(kind="bar", stacked=True, figsize=(6, 4), title="Top-K Source Stacked")
        fig = ax.get_figure()
        from src.reporting.plots import save_figure

        save_figure(fig, figures / "fig_topk_source_stacked")
        generated.append("fig_topk_source_stacked")


def generate_visuals(config: dict) -> tuple[list[str], list[str]]:
    """Generate all available visual reports from real experiment files."""
    configure_matplotlib()
    dirs = report_dirs(config)
    reports, figures, tables = dirs["reports"], dirs["figures"], dirs["tables"]
    generated: list[str] = []
    missing: list[str] = []

    main, main_missing = load_main_results(config)
    missing.extend(main_missing)
    main10 = k_slice(main, 10)
    if not main.empty:
        table = main_result_table(main)
        write_table(table, tables / "table_main_results.csv", tables / "table_main_results.md")
        target_model = "Safe-Fusion LLM-SKGRec" if "Safe-Fusion LLM-SKGRec" in set(main["model"].astype(str)) else "LLM-SKGRec"
        improvement = relative_improvement_table(main, target_model)
        write_table(improvement, tables / "table_relative_improvement.csv", tables / "table_relative_improvement.md")
        _record(generated, missing, bar_metric(main10, "ndcg", figures / "fig_main_ndcg_at_k", "Main Results: NDCG@10", "NDCG@10"), "fig_main_ndcg_at_k", "主实验缺少 ndcg 指标，未生成 fig_main_ndcg_at_k。")
        _record(generated, missing, bar_metric(main10, "recall", figures / "fig_main_recall_at_k", "Main Results: Recall@10", "Recall@10"), "fig_main_recall_at_k", "主实验缺少 recall 指标，未生成 fig_main_recall_at_k。")
        _record(generated, missing, bar_metric(main10, "mrr", figures / "fig_main_mrr_at_k", "Main Results: MRR@10", "MRR@10"), "fig_main_mrr_at_k", "主实验缺少 mrr 指标，未生成 fig_main_mrr_at_k。")
        _record(generated, missing, heatmap(main10, ["precision", "recall", "ndcg", "mrr", "hitrate", "coverage", "diversity", "concept_coverage"], figures / "fig_main_metrics_heatmap", "Main Metrics Heatmap @10"), "fig_main_metrics_heatmap", "主实验缺少可用指标，未生成 fig_main_metrics_heatmap。")
        _record(generated, missing, relative_improvement(improvement, figures / "fig_relative_improvement"), "fig_relative_improvement", "缺少 LLM-SKGRec 或对照 baseline，未生成 fig_relative_improvement。")
        for metric, name in [("concept_coverage", "fig_concept_coverage"), ("coverage", "fig_coverage"), ("diversity", "fig_diversity")]:
            _record(generated, missing, bar_metric(main10, metric, figures / name, f"{metric}@10", metric), name, f"主实验缺少 {metric} 指标，未生成 {name}。")
        prereq_metric = "prereq_pass" if "prereq_pass" in main10 else "concept_coverage"
        _record(generated, missing, bar_metric(main10, prereq_metric, figures / "fig_prereq_pass", "Prereq/Concept Pass @10", prereq_metric), "fig_prereq_pass", "缺少 PrereqPass/ConceptCoverage 指标，未生成 fig_prereq_pass。")

    ablation, reason = read_csv_optional(reports / "ablation_results.csv")
    if reason:
        missing.append(reason)
    elif not ablation.empty:
        ablation10 = k_slice(ablation, 10)
        write_table(ablation10, tables / "table_ablation_results.csv", tables / "table_ablation_results.md")
        drops = ablation_drop_table(ablation)
        write_table(drops, tables / "table_ablation_drop.csv", tables / "table_ablation_drop.md")
        _record(generated, missing, bar_metric(ablation10, "ndcg", figures / "fig_ablation_ndcg10", "Ablation: NDCG@10", "NDCG@10"), "fig_ablation_ndcg10", "消融实验缺少 ndcg，未生成 fig_ablation_ndcg10。")
        _record(generated, missing, bar_metric(ablation10, "recall", figures / "fig_ablation_recall10", "Ablation: Recall@10", "Recall@10"), "fig_ablation_recall10", "消融实验缺少 recall，未生成 fig_ablation_recall10。")
        _record(generated, missing, bar_metric(drops.rename(columns={"variant": "model"}), "ndcg_drop", figures / "fig_ablation_drop", "Ablation Drop vs Full", "NDCG@10 drop"), "fig_ablation_drop", "缺少 Full LLM-SKGRec 基准，未生成 fig_ablation_drop。")

    cold, reason = read_csv_optional(reports / "cold_start_results.csv")
    if reason:
        missing.append(reason)
    elif not cold.empty:
        write_table(cold, tables / "table_cold_start_results.csv", tables / "table_cold_start_results.md")
        _record(generated, missing, grouped_bar(cold, "group", "recall", figures / "fig_cold_start_recall10", "Cold Start: Recall@10"), "fig_cold_start_recall10", "冷启动实验缺少 recall，未生成 fig_cold_start_recall10。")
        _record(generated, missing, grouped_bar(cold, "group", "ndcg", figures / "fig_cold_start_ndcg10", "Cold Start: NDCG@10"), "fig_cold_start_ndcg10", "冷启动实验缺少 ndcg，未生成 fig_cold_start_ndcg10。")
        _record(generated, missing, grouped_bar(cold, "group", "mrr", figures / "fig_cold_start_mrr10", "Cold Start: MRR@10"), "fig_cold_start_mrr10", "冷启动实验缺少 mrr，未生成 fig_cold_start_mrr10。")
        _record(generated, missing, grouped_bar(cold, "group", "recall", figures / "fig_cold_start_groups", "Cold Start Groups by Model"), "fig_cold_start_groups", "冷启动实验为空，未生成 fig_cold_start_groups。")

    teacher = load_teacher_scores(config)
    if not teacher.empty:
        counts = teacher["teacher_backend"].value_counts().to_dict() if "teacher_backend" in teacher else {}
        write_table(pd.DataFrame([{"teacher_backend": key, "samples": value} for key, value in counts.items()]), tables / "table_teacher_summary.csv", tables / "table_teacher_summary.md")
        _record(generated, missing, pie_or_bar(counts, figures / "fig_teacher_source_ratio", "Teacher Source Ratio"), "fig_teacher_source_ratio", "teacher_scores 为空，未生成 fig_teacher_source_ratio。")
        _record(generated, missing, histogram(teacher, "teacher_score", "teacher_backend", figures / "fig_teacher_score_distribution", "Teacher Score Distribution"), "fig_teacher_score_distribution", "teacher_scores 缺少 score，未生成 fig_teacher_score_distribution。")
    reranker_log, reason = read_csv_optional(reports / "reranker_training_log.csv")
    if reason:
        missing.append(reason)
    else:
        write_table(reranker_log.head(20), tables / "table_teacher_policy_results.csv", tables / "table_teacher_policy_results.md")
        _record(generated, missing, line_loss(reranker_log, figures / "fig_reranker_loss", "Reranker Training Loss"), "fig_reranker_loss", "reranker 日志缺少 loss，未生成 fig_reranker_loss。")
        _record(generated, missing, line_loss(reranker_log, figures / "fig_reranker_loss_curve", "Reranker Loss Curve"), "fig_reranker_loss_curve", "reranker 日志缺少 loss，未生成 fig_reranker_loss_curve。")

    if not reranker_log.empty:
        _record(generated, missing, line_loss(reranker_log, figures / "fig_kd_loss_curve", "Reranker KD/Pairwise Loss Curve"), "fig_kd_loss_curve", "reranker log lacks loss columns; fig_kd_loss_curve was not generated.")
    if not ablation.empty and {"model", "ndcg"}.issubset(ablation.columns):
        policy_rows = ablation[ablation["model"].astype(str).isin(["Full LLM-SKGRec", "w/o Teacher Distillation"])].copy()
        if not policy_rows.empty:
            policy_rows["teacher_policy"] = policy_rows["model"].replace({"Full LLM-SKGRec": "hybrid", "w/o Teacher Distillation": "w/o teacher"})
            _record(generated, missing, pie_or_bar(dict(zip(policy_rows["teacher_policy"], pd.to_numeric(policy_rows["ndcg"], errors="coerce").fillna(0.0))), figures / "fig_teacher_policy_compare", "Teacher Policy Compare (NDCG@10)"), "fig_teacher_policy_compare", "teacher policy comparison data is missing.")

    api = load_api_usage(config)
    manifest = load_manifest(config)
    model_counts, task_counts = _api_counts(api, manifest)
    write_table(pd.DataFrame([{"name": key, "value": value} for key, value in {**model_counts, **task_counts}.items()]), tables / "table_api_usage.csv", tables / "table_api_usage.md")
    _record(generated, missing, pie_or_bar(model_counts, figures / "fig_api_calls_by_model", "API Calls by Model"), "fig_api_calls_by_model", "缺少 API usage，未生成 fig_api_calls_by_model。")
    _record(generated, missing, pie_or_bar(task_counts, figures / "fig_api_calls_by_task", "API Calls by Task"), "fig_api_calls_by_task", "缺少 API usage，未生成 fig_api_calls_by_task。")
    cache_counts = {
        "cache_hit": int(api.get("LLM cache hits", api.get("embedding cache hit", 0)) or 0),
        "cache_miss": int(api.get("LLM cache misses", api.get("embedding cache miss", task_counts.get("embedding", 0))) or 0),
    }
    _record(generated, missing, pie_or_bar(cache_counts, figures / "fig_cache_hit_miss", "Cache Hit/Miss"), "fig_cache_hit_miss", "缺少 cache hit/miss 统计，未生成 fig_cache_hit_miss。")
    budget_counts = {"used_llm_calls": task_counts.get("course_tagger", 0) + task_counts.get("student_profile", 0) + task_counts.get("teacher_scoring", 0) + task_counts.get("explanation", 0), "used_embedding_calls": task_counts.get("embedding", 0)}
    _record(generated, missing, pie_or_bar(budget_counts, figures / "fig_budget_usage", "Budget Usage"), "fig_budget_usage", "缺少 budget usage，未生成 fig_budget_usage。")
    _record(generated, missing, pie_or_bar({"fallback": task_counts.get("fallback", 0)}, figures / "fig_fallback_summary", "Fallback Summary"), "fig_fallback_summary", "缺少 fallback 统计，未生成 fig_fallback_summary。")

    _plot_recall_sources(config, figures, generated, missing)

    for filename, fig_name, title in [
        ("lightgcn_training_log.csv", "fig_lightgcn_loss", "LightGCN Training Loss"),
        ("contrastive_training_log.csv", "fig_contrastive_loss", "Contrastive Training Loss"),
    ]:
        log, reason = read_csv_optional(reports / filename)
        if reason:
            missing.append(f"该训练日志未生成，因此未绘制该曲线：{filename}")
        else:
            _record(generated, missing, line_loss(log, figures / fig_name, title), fig_name, f"{filename} 缺少 loss 列，未生成 {fig_name}。")

    processed = project_path(config, "processed_dir")
    courses, _ = read_csv_optional(processed / "courses.csv")
    if not courses.empty:
        if "category" in courses:
            _record(generated, missing, pie_or_bar(courses["category"].fillna("unknown").astype(str).value_counts().head(20).to_dict(), figures / "fig_course_category_distribution", "Course Category Distribution"), "fig_course_category_distribution", "课程类别为空，未生成 fig_course_category_distribution。")
        if "difficulty" in courses:
            _record(generated, missing, pie_or_bar(courses["difficulty"].fillna("unknown").astype(str).value_counts().to_dict(), figures / "fig_course_difficulty_distribution", "Course Difficulty Distribution"), "fig_course_difficulty_distribution", "课程难度为空，未生成 fig_course_difficulty_distribution。")
    emb_path = project_path(config, "artifacts_dir") / "course_embeddings.npy"
    if emb_path.exists() and not courses.empty:
        embeddings = np.load(emb_path)
        labels = courses.get("category", pd.Series(["unknown"] * len(courses))).astype(str).tolist()
        labels = labels[: embeddings.shape[0]]
        _record(generated, missing, embedding_2d(embeddings, labels, figures / "fig_course_embedding_2d"), "fig_course_embedding_2d", "课程 embedding 不足，未生成 fig_course_embedding_2d。")
    else:
        missing.append("缺少 course_embeddings.npy 或 courses.csv，未生成 fig_course_embedding_2d。")
    kg, reason = read_csv_optional(processed / "kg_edges.csv")
    if reason:
        missing.append(reason)
    else:
        _record(generated, missing, kg_sample(kg, figures / "fig_kg_sample"), "fig_kg_sample", "KG 边为空或 networkx 不可用，未生成 fig_kg_sample。")

    summary = ["# Visual Report Generation Summary", "", "## Generated"] + [f"- {name}" for name in generated]
    summary += ["", "## Missing / Skipped"] + [f"- {item}" for item in sorted(set(missing))]
    (reports / "visual_report_summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return generated, missing


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    generated, missing = generate_visuals(config)
    print(f"generated={len(generated)} missing_or_skipped={len(set(missing))}")


if __name__ == "__main__":
    main()
