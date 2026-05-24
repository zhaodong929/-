"""Final Markdown and dashboard report writer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.config import project_path
from src.reporting.loaders import (
    load_api_usage,
    load_data_stats,
    load_main_results,
    load_manifest,
    load_teacher_scores,
    read_csv_optional,
    report_dirs,
)
from src.reporting.tables import relative_improvement_table
from src.reporting.tables import ablation_drop_table
from src.utils.io import load_json


def _best_model(results: pd.DataFrame) -> tuple[str, float]:
    if results.empty or "model" not in results or "ndcg" not in results:
        return "N/A", 0.0
    data = results[results["k"].astype(str) == "10"] if "k" in results else results
    row = data.sort_values("ndcg", ascending=False).iloc[0]
    return str(row["model"]), float(row["ndcg"])


def _teacher_counts(config: dict[str, Any]) -> tuple[int, int]:
    reports = project_path(config, "reports_dir")
    log, _ = read_csv_optional(reports / "reranker_training_log.csv")
    if not log.empty and {"remote_teacher_samples", "heuristic_teacher_samples"}.issubset(log.columns):
        row = log.iloc[-1]
        return int(row.get("remote_teacher_samples", 0) or 0), int(row.get("heuristic_teacher_samples", 0) or 0)
    scores = load_teacher_scores(config)
    if scores.empty or "teacher_backend" not in scores:
        return 0, 0
    return int((scores["teacher_backend"] == "remote_llm_teacher").sum()), int((scores["teacher_backend"] == "heuristic_teacher").sum())


def _paper_readiness(manifest: dict[str, Any], missing: list[str]) -> str:
    mode = manifest.get("mode", "unknown")
    if mode == "api_quick":
        return "本结果仅用于 API smoke test，不作为论文最终实验。"
    if mode in {"paper_subset", "sampled_full"}:
        return "当前结果基于分层抽样用户子集，不是全量 199,199 用户实验；可作为毕设论文主实验候选，但论文中必须说明抽样策略。"
    if missing:
        return "当前实验产物不完整，不能直接作为论文最终结果。"
    if mode == "algorithm_full":
        return "当前结果可作为主实验候选，但仍需结合 llm_teacher_subset/full 的教师蒸馏、消融和冷启动结果。"
    if mode == "full":
        return "若主实验、消融、冷启动和 API 统计均完整，该结果可作为论文最终候选结果。"
    return "当前 mode 未标记为论文最终实验。"


def write_final_report(config: dict[str, Any], mode: str = "full", missing_notes: list[str] | None = None) -> Path:
    """Write reports/final_full_report.md from real artifacts."""
    dirs = report_dirs(config)
    reports = dirs["reports"]
    manifest = load_manifest(config)
    stats = load_data_stats(config)
    api = load_api_usage(config)
    sampling = load_json(reports / "sampling_report.json", {})
    reuse = load_json(reports / "evaluation_reuse_report.json", {})
    integrity = load_json(reports / "experiment_integrity_check.json", {})
    fusion_config = load_json(reports / "reranker_fusion_config.json", {})
    reranker_log, _ = read_csv_optional(reports / "reranker_training_log.csv")
    main_results, main_missing = load_main_results(config)
    ablation, ablation_missing = read_csv_optional(reports / "ablation_results.csv")
    cold, cold_missing = read_csv_optional(reports / "cold_start_results.csv")
    missing = list(missing_notes or []) + main_missing
    for reason in (ablation_missing, cold_missing):
        if reason:
            missing.append(reason)
    remote_teacher, heuristic_teacher = _teacher_counts(config)
    remote_teacher_coverage = 0.0
    pairwise_lambda = ""
    if not reranker_log.empty:
        last_log = reranker_log.iloc[-1]
        remote_teacher_coverage = float(last_log.get("remote_teacher_coverage", 0.0) or 0.0)
        pairwise_lambda = last_log.get("pairwise_lambda", "")
    best_model, best_ndcg = _best_model(main_results)
    improvement_target = "Safe-Fusion LLM-SKGRec" if not main_results.empty and "Safe-Fusion LLM-SKGRec" in set(main_results["model"].astype(str)) else "LLM-SKGRec"
    improvement = relative_improvement_table(main_results, improvement_target)
    readiness = _paper_readiness(manifest, missing)

    lines = [
        "# LLM-SKGRec Full Experiment Report",
        "",
        "## 1. 实验运行摘要",
        f"- requested_report_mode: `{mode}`",
        f"- manifest_mode: `{manifest.get('mode', 'unknown')}`",
        f"- data_hash: `{manifest.get('data_hash', '')}`",
        f"- embedding_model: `{manifest.get('embedding_model', config.get('embedding', {}).get('model', ''))}`",
        f"- embedding_backend: `{manifest.get('embedding_backend', '')}`",
        f"- embedding_dim: `{manifest.get('embedding_dim', '')}`",
        f"- cheap_model: `{manifest.get('cheap_model', '')}`",
        f"- strong_model: `{manifest.get('strong_model', '')}`",
        f"- llm_api_enabled: `{manifest.get('llm_api_enabled', '')}`",
        f"- fallback_used: `{manifest.get('fallback_used', '')}`",
        f"- remote_teacher_samples: `{remote_teacher}`",
        f"- heuristic_teacher_samples: `{heuristic_teacher}`",
        f"- remote_teacher_coverage: `{remote_teacher_coverage:.4f}`",
        f"- best_beta: `{fusion_config.get('beta', '')}`",
        f"- semantic_weight: `{fusion_config.get('semantic_weight', '')}`",
        f"- graph_weight: `{1.0 - float(fusion_config.get('semantic_weight', 1.0)) if fusion_config.get('semantic_weight', '') != '' else ''}`",
        f"- kg_weight: `{fusion_config.get('kg_weight', '')}`",
        f"- pairwise_lambda: `{pairwise_lambda}`",
        f"- paper_readiness: {readiness}",
        "",
    ]
    if manifest.get("mode") in {"paper_subset", "sampled_full"}:
        lines += [
            f"- subset_label: `{integrity.get('subset_label', '')}`",
            "- `tuning subset (2000 users)` is only a tuning validation and must not be described as the 10000-user paper main experiment.",
            "- `paper main subset (10000 users)` can be used as a paper main subset candidate after baseline provenance validation.",
            "",
        ]
    if reuse:
        lines += [
            "### Baseline Reuse",
            f"- {reuse.get('baseline_note', '')}",
            f"- {reuse.get('method_results_note', '')}",
            f"- only_methods: `{', '.join(reuse.get('only_methods', []))}`",
            "",
        ]
    if manifest.get("mode") == "api_quick":
        lines += ["> **本结果仅用于 API smoke test，不作为论文最终实验。**", ""]
    if manifest.get("mode") in {"paper_subset", "sampled_full"}:
        lines += [
            "> **当前结果基于 paper_subset / sampled_full 分层用户抽样实验，不是全量 199,199 用户实验。课程、课程文本、课程 embedding 和课程知识图谱尽量保留全量；用户侧默认抽样 10,000 人。**",
            "",
            "### Sampling Report 摘要",
            f"- sample_strategy: `{sampling.get('sample_strategy', manifest.get('sample_strategy', ''))}`",
            f"- sample_frac: `{sampling.get('sample_frac', manifest.get('sample_frac', ''))}`",
            f"- sample_max_users: `{sampling.get('sample_max_users', manifest.get('sample_max_users', ''))}`",
            f"- sample_seed: `{sampling.get('sample_seed', manifest.get('sample_seed', ''))}`",
            f"- raw_users: `{sampling.get('raw_users', manifest.get('raw_users', 0))}`",
            f"- sampled_users: `{sampling.get('sampled_users', manifest.get('sampled_users', 0))}`",
            f"- raw_interactions: `{sampling.get('raw_interactions', manifest.get('raw_interactions', 0))}`",
            f"- sampled_interactions: `{sampling.get('sampled_interactions', manifest.get('sampled_interactions', 0))}`",
            f"- keep_all_courses: `{sampling.get('keep_all_courses', manifest.get('keep_all_courses', True))}`",
            f"- keep_all_course_kg: `{sampling.get('keep_all_course_kg', manifest.get('keep_all_course_kg', True))}`",
            "- 所有模型在同一个抽样后的 train / valid / test 上公平比较。",
            "",
        ]
    if missing:
        lines += ["### 缺失说明"] + [f"- {item}" for item in sorted(set(missing))] + [""]

    lines += [
        "## 2. 数据集统计",
        f"- 课程数: `{stats.get('courses', 0)}`",
        f"- 学生数: `{stats.get('students', 0)}`",
        f"- 交互数: `{stats.get('interactions', 0)}`",
        f"- train/valid/test: `{stats.get('train', 0)}` / `{stats.get('valid', 0)}` / `{stats.get('test', 0)}`",
        f"- KG 边数: `{stats.get('kg_edges', 0)}`",
        f"- concept prerequisite 边数: `{stats.get('concept_prerequisite_edges', 0)}`",
        "",
        "## 3. 主实验结果",
    ]
    if main_results.empty:
        lines.append("- 由于缺少主实验结果 CSV，未生成主实验分析。")
    else:
        lines += [
            "- 主实验表: [table_main_results.md](tables/table_main_results.md)",
            "- 主实验图: `reports/figures/fig_main_ndcg_at_k.png`, `fig_main_recall_at_k.png`, `fig_main_mrr_at_k.png`",
            f"- 当前 NDCG@10 最优模型: `{best_model}`，NDCG@10=`{best_ndcg:.6f}`。",
        ]
        if not improvement.empty:
            for _, row in improvement.iterrows():
                values = row.to_dict()
                baseline = values.get("baseline")
                ndcg_gain = values.get("ndcg@10_improvement_pct")
                recall_gain = values.get("recall@10_improvement_pct")
                mrr_gain = values.get("mrr@10_improvement_pct")
                lines.append(f"- LLM-SKGRec 相对 `{baseline}`: Recall@10 `{recall_gain}`%, NDCG@10 `{ndcg_gain}`%, MRR@10 `{mrr_gain}`%。")
        lines.append("- 若提升为负，说明当前 split 或 teacher 覆盖下完整模型未优于该 baseline，论文中必须如实解释。")
    lines += ["", "## 4. 消融实验"]
    if ablation.empty:
        lines.append("- 由于缺少 ablation_results.csv，未生成消融图和模块贡献分析。")
    else:
        full = ablation[ablation["model"].astype(str).str.contains("Full", case=False, na=False)]
        full_ndcg = float(full.iloc[0]["ndcg"]) if not full.empty and "ndcg" in full else 0.0
        drops = ablation_drop_table(ablation)
        biggest_drop = drops.sort_values("ndcg_drop", ascending=False).iloc[0].to_dict() if not drops.empty else {}
        anomalies = drops[drops["is_anomaly"].astype(bool)] if not drops.empty and "is_anomaly" in drops else pd.DataFrame()
        lines += [
            "- 消融表: [table_ablation_results.md](tables/table_ablation_results.md)",
            "- 消融图: `fig_ablation_ndcg10.png`, `fig_ablation_drop.png`",
            f"- Full LLM-SKGRec NDCG@10=`{full_ndcg:.6f}`。",
            f"- 当前下降最大的变体: `{biggest_drop.get('variant', 'N/A')}`，NDCG@10 drop=`{biggest_drop.get('ndcg_drop', 'N/A')}`。",
        ]
        if anomalies.empty:
            lines.append("- 当前消融结果未出现高于 Full 的异常变体，整体符合模块贡献分析预期。")
        else:
            names = ", ".join(anomalies["variant"].astype(str).tolist())
            lines.append(f"- 异常/需解释: `{names}` 高于 Full，不能强行解释为对应模块有效；可能原因包括抽样分布、权重设置、teacher 覆盖不足或模块组合权重未调优。")
    lines += ["", "## 5. 冷启动实验"]
    if cold.empty:
        lines.append("- 由于缺少 cold_start_results.csv，未生成冷启动图和冷启动论证。")
    else:
        zero = cold[cold["group"].astype(str).eq("simulated_zero_history")]
        support = "无法判断"
        if not zero.empty:
            llm = zero[zero["model"].astype(str).eq("LLM-SKGRec")]
            lightgcn = zero[zero["model"].astype(str).eq("LightGCN")]
            semantic = zero[zero["model"].astype(str).eq("Semantic Embedding")]
            llm_ndcg = float(llm.iloc[0]["ndcg"]) if not llm.empty else None
            light_ndcg = float(lightgcn.iloc[0]["ndcg"]) if not lightgcn.empty else None
            sem_ndcg = float(semantic.iloc[0]["ndcg"]) if not semantic.empty else None
            if llm_ndcg is not None and light_ndcg is not None and llm_ndcg > light_ndcg and (sem_ndcg is None or llm_ndcg >= sem_ndcg):
                support = f"支持：simulated_zero_history 下 LLM-SKGRec NDCG@10={llm_ndcg:.6f}，高于 LightGCN={light_ndcg:.6f}"
            elif llm_ndcg is not None and light_ndcg is not None and llm_ndcg > light_ndcg:
                support = f"部分支持但不充分：LLM-SKGRec NDCG@10={llm_ndcg:.6f} 高于 LightGCN={light_ndcg:.6f}，但未超过 Semantic Embedding"
            else:
                support = "不充分：simulated_zero_history 下 LLM-SKGRec 未明显优于 LightGCN"
            if sem_ndcg is not None:
                support += f"，Semantic Embedding={sem_ndcg:.6f}"
        lines += [
            "- 冷启动表: [table_cold_start_results.md](tables/table_cold_start_results.md)",
            "- 冷启动图: `fig_cold_start_recall10.png`, `fig_cold_start_ndcg10.png`, `fig_cold_start_mrr10.png`",
            "- `simulated_zero_history` 属于模拟零历史场景；若无真实兴趣字段，不能写成真实零历史画像。",
            f"- LLM 学生画像缓解冷启动论点: {support}。",
        ]
    lines += [
        "",
        "## 6. 课程合理性分析",
        "- 图表包括 `fig_prereq_pass.png`, `fig_concept_coverage.png`, `fig_coverage.png`, `fig_diversity.png`（仅在对应指标存在时生成）。",
        "- 教育推荐除了准确率，也需要关注先修概念、知识覆盖、课程覆盖和多样性。",
        "",
        "## 7. 教师蒸馏分析",
        f"- remote teacher score rows: `{remote_teacher}`",
        f"- heuristic teacher score rows: `{heuristic_teacher}`",
        "- qwen3.6-plus teacher 只应作为离线子集教师信号；在线排序由 MLP reranker 完成。",
        "- 教师蒸馏图表包括 `fig_teacher_source_ratio.png`, `fig_teacher_score_distribution.png`, `fig_reranker_loss.png`。",
        "",
        "## 8. 成本感知 API 分析",
        f"- API summary mode: `{api.get('mode', api.get('mode ', 'unknown'))}`",
        f"- cheap_model calls: `{api.get('cheap_model 璋冪敤娆℃暟', api.get('cheap_model 调用次数', 'unknown'))}`",
        f"- strong_model calls: `{api.get('strong_model 璋冪敤娆℃暟', api.get('strong_model 调用次数', 'unknown'))}`",
        f"- fallback count: `{api.get('fallback 娆℃暟', api.get('fallback 次数', 'unknown'))}`",
        "- 分层路由避免对全量 user × candidate 盲目调用 qwen3.6-plus，更适合可控实验和部署。",
        "",
        "## 9. 推荐案例分析",
    ]
    case_files = sorted((reports / "cases").glob("case_user_*.md"))
    if not case_files:
        lines.append("- 尚未生成 case study；请运行 `python scripts/generate_case_studies.py --mode full --num-cases 5`。")
    else:
        lines += [f"- [{path.name}](cases/{path.name})" for path in case_files]
    lines += [
        "",
        "## 10. 结论",
        f"- {readiness}",
        "- 如果当前为 api_quick，只能说明 API 链路、缓存、预算和小样本 smoke test 已通过。",
        "- 如果当前为 paper_subset/sampled_full，可作为毕设主实验候选，但必须在论文中说明分层用户抽样。",
        "- 如果需要全量用户结果，下一步应运行 algorithm_full/full 并重新生成本报告。",
    ]
    path = reports / "final_full_report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_dashboard(config: dict[str, Any]) -> Path:
    """Create a simple static HTML dashboard embedding generated PNGs."""
    dirs = report_dirs(config)
    reports = dirs["reports"]
    figures = sorted((reports / "figures").glob("*.png"))
    cases = sorted((reports / "cases").glob("case_user_*.md"))
    sections = [
        ("Run Summary", ["fig_api_calls_by_model.png", "fig_cache_hit_miss.png"]),
        ("Main Results", ["fig_main_ndcg_at_k.png", "fig_main_recall_at_k.png", "fig_relative_improvement.png"]),
        ("Ablation", ["fig_ablation_ndcg10.png", "fig_ablation_drop.png"]),
        ("Cold Start", ["fig_cold_start_recall10.png", "fig_cold_start_ndcg10.png"]),
        ("Teacher Distillation", ["fig_teacher_source_ratio.png", "fig_teacher_score_distribution.png", "fig_reranker_loss.png"]),
        ("API Usage", ["fig_api_calls_by_task.png", "fig_budget_usage.png", "fig_fallback_summary.png"]),
        ("Case Studies", []),
    ]
    available = {path.name: path for path in figures}
    html = [
        "<!doctype html><html><head><meta charset='utf-8'><title>LLM-SKGRec Experiment Dashboard</title>",
        "<style>body{font-family:Arial, sans-serif;margin:32px;line-height:1.5} img{max-width:920px;width:100%;border:1px solid #ddd;margin:8px 0 24px} nav a{margin-right:16px} code{background:#f5f5f5;padding:2px 4px}</style>",
        "</head><body><h1>LLM-SKGRec Experiment Dashboard</h1><nav>",
    ]
    html += [f"<a href='#{title.replace(' ', '-')}'> {title}</a>" for title, _ in sections]
    html.append("</nav>")
    for title, names in sections:
        html.append(f"<h2 id='{title.replace(' ', '-')}'>{title}</h2>")
        if title == "Case Studies":
            if cases:
                html += [f"<p><a href='cases/{path.name}'>{path.name}</a></p>" for path in cases]
            else:
                html.append("<p>No case studies generated.</p>")
            continue
        rendered = False
        for name in names:
            if name in available:
                html.append(f"<h3>{name}</h3><img src='figures/{name}' alt='{name}'>")
                rendered = True
        if not rendered:
            html.append("<p>Required source files were missing, so this section has no generated figure.</p>")
    html.append("</body></html>")
    path = reports / "experiment_dashboard.html"
    path.write_text("\n".join(html), encoding="utf-8")
    return path
