"""Update the thesis DOCX with the latest experiment results.

This script is intentionally deterministic: it reads real experiment artifacts,
rewrites Chapter 5, and updates only the abstract/conclusion paragraphs that
must reflect the latest experimental conclusion.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
IN_DOC = ROOT / "LLM-SKGRec_毕业论文_理论更新_实验占位版.docx"
OUT_DOC = ROOT / "LLM-SKGRec_毕业论文_实验结果补全版.docx"
SUMMARY = ROOT / "reports" / "thesis_update_summary.md"
FIG = ROOT / "reports" / "figures"


def read_md_value(text: str, key: str, default: str = "") -> str:
    match = re.search(rf"- {re.escape(key)}: `([^`]+)`", text)
    return match.group(1) if match else default


def clear_and_set(paragraph, text: str) -> None:
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        paragraph.runs[0].text = text
    else:
        paragraph.add_run(text)


def main() -> None:
    manifest = json.loads((ROOT / "artifacts" / "run_manifest.json").read_text(encoding="utf-8"))
    base = pd.read_csv(ROOT / "reports" / "baseline_results.csv")
    llm_raw = pd.read_csv(ROOT / "reports" / "llm_skgrec_results.csv")

    # Thesis naming: Safe-Fusion is the final LLM-SKGRec, and the unfused row is omitted.
    llm = llm_raw[llm_raw["model"] != "LLM-SKGRec"].copy()
    llm["model"] = llm["model"].replace({"Safe-Fusion LLM-SKGRec": "LLM-SKGRec"})
    all_df = pd.concat([base, llm], ignore_index=True, sort=False)
    order = [
        "Popularity",
        "ItemCF",
        "BPR-MF",
        "LightGCN",
        "Semantic Embedding",
        "LLM + Embedding",
        "LightGCN + Semantic",
        "LLM-SKGRec",
    ]
    k10 = all_df[all_df["k"] == 10].copy()
    k10["model"] = pd.Categorical(k10["model"], categories=order, ordered=True)
    k10 = k10.sort_values("model")
    proposal = k10[k10["model"].astype(str) == "LLM-SKGRec"].iloc[0]
    baselines = k10[k10["model"].astype(str) != "LLM-SKGRec"]
    strongest = baselines.loc[baselines["ndcg"].idxmax()]
    rel = {
        metric: (proposal[metric] - strongest[metric]) / strongest[metric] * 100
        for metric in ["recall", "ndcg", "mrr"]
    }

    ablation = pd.read_csv(ROOT / "reports" / "ablation_results.csv")
    full_ab = ablation[ablation["model"] == "Full LLM-SKGRec"].iloc[0]
    ablation = ablation.copy()
    ablation["ndcg_drop_vs_full"] = full_ab["ndcg"] - ablation["ndcg"]
    max_drop_row = (
        ablation[ablation["model"] != "Full LLM-SKGRec"]
        .sort_values("ndcg_drop_vs_full", ascending=False)
        .iloc[0]
    )
    higher_than_full = ablation[
        (ablation["model"] != "Full LLM-SKGRec") & (ablation["ndcg"] > full_ab["ndcg"])
    ]

    fusion_md = (ROOT / "reports" / "reranker_fusion_report.md").read_text(encoding="utf-8")
    best_beta = float(read_md_value(fusion_md, "best_beta", "0"))
    semantic_weight = float(read_md_value(fusion_md, "best_semantic_weight", "0"))
    graph_weight = float(read_md_value(fusion_md, "best_graph_weight", "0"))
    kg_weight = float(read_md_value(fusion_md, "best_kg_weight", "0"))
    val_ndcg = float(read_md_value(fusion_md, "validation_ndcg10", "0"))
    test_ndcg = float(read_md_value(fusion_md, "test_ndcg10", "0"))

    rerank_log = pd.read_csv(ROOT / "reports" / "reranker_training_log.csv")
    rerow = rerank_log.iloc[0]
    remote_teacher_samples = int(float(rerow.get("remote_teacher_samples", 0)))
    heuristic_teacher_samples = int(float(rerow.get("heuristic_teacher_samples", 0)))
    remote_teacher_coverage = float(rerow.get("remote_teacher_coverage", 0))
    pairwise_lambda = float(rerow.get("pairwise_lambda", 0))
    lambda_kd = float(rerow.get("lambda_kd", 0))

    api_md = (ROOT / "reports" / "api_usage_summary.md").read_text(encoding="utf-8")
    api_stats = {
        "LLM remote API calls": read_md_value(api_md, "LLM remote API calls"),
        "LLM cache hits": read_md_value(api_md, "LLM cache hits"),
        "LLM cache misses": read_md_value(api_md, "LLM cache misses"),
        "cheap_model": read_md_value(api_md, "cheap_model"),
        "strong_model": read_md_value(api_md, "strong_model"),
        "qwen3.6-flash remote calls": read_md_value(api_md, "qwen3.6-flash real remote calls"),
        "qwen3.6-flash cache hits": read_md_value(api_md, "qwen3.6-flash cache hits"),
        "qwen3.6-plus calls": read_md_value(api_md, "qwen3.6-plus calls"),
        "qwen3.6-plus-2026-04-02 calls": read_md_value(api_md, "qwen3.6-plus-2026-04-02 calls"),
        "embedding calls": read_md_value(api_md, "embedding calls"),
        "fallback count": read_md_value(api_md, "fallback count"),
        "teacher scoring calls": read_md_value(api_md, "teacher scoring calls"),
    }

    integrity_path = ROOT / "reports" / "experiment_integrity_check.md"
    integrity = integrity_path.read_text(encoding="utf-8") if integrity_path.exists() else ""
    baseline_reusable = "baseline_reusable: `True`" in integrity

    case_paths = sorted((ROOT / "reports" / "cases").glob("case_user_*.json"))[:3]
    cases = []
    for path in case_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        cases.append(
            {
                "path": path,
                "data": data,
                "features": data.get("rerank_features", [])[:5],
                "top": data.get("final_topk", [])[:3],
            }
        )

    doc = Document(str(IN_DOC))
    try:
        doc.styles["Normal"].font.name = "宋体"
        doc.styles["Normal"].font.size = Pt(10.5)
    except Exception:
        pass

    # Remove placeholder labels in the manual TOC.
    for paragraph in doc.paragraphs:
        text = paragraph.text
        repl = (
            text.replace("第5章  实验设计与结果分析（待补充）", "第5章  实验设计与结果分析")
            .replace("（Codex补充）", "")
            .replace("（Codex 补充）", "")
            .replace("（待 Codex 补充）", "")
            .replace("（待补充）", "")
        )
        if repl != text:
            clear_and_set(paragraph, repl)

    # Abstract updates.
    # Synchronize the terminology in Chapter 4 without changing its theoretical structure.
    for paragraph in doc.paragraphs:
        if "不将其命名为 Safe-Fusion LLM-SKGRec" in paragraph.text:
            clear_and_set(
                paragraph,
                paragraph.text.replace(
                    "不将其命名为 Safe-Fusion LLM-SKGRec",
                    "不额外命名为融合变体",
                ),
            )

    clear_and_set(
        doc.paragraphs[24],
        "在线教育平台课程资源持续扩张，学习者在面对大量课程时容易出现选择成本高、学习路径不清晰和推荐理由不足等问题。传统协同过滤、矩阵分解和图推荐方法能够利用历史选课行为建模用户偏好，但在课程语义理解、先修约束表达和推荐解释方面仍存在不足。针对上述问题，本文围绕 MOOCCube 课程数据集，研究融合大语言模型语义增强与课程知识图谱的个性化课程推荐方法。",
    )
    clear_and_set(
        doc.paragraphs[25],
        "本文提出面向课程推荐的语义知识图谱增强推荐模型 LLM-SKGRec。模型使用 text-embedding-v4 对课程文本和学习者画像进行语义向量化，结合 FAISS 语义召回、LightGCN 图召回、课程知识图谱先修约束、语义—结构对比学习、离线 LLM 教师信号和融合排序模块完成最终 Top-K 推荐。为控制大模型调用成本，系统采用 qwen3.6-flash 处理低成本语义增强任务，使用 qwen3.6-plus-2026-04-02 在抽样候选集上生成教师信号，在线排序阶段不调用强模型直接决定推荐列表。",
    )
    clear_and_set(
        doc.paragraphs[26],
        f"实验在保留全量 {manifest.get('retained_courses', 706)} 门课程和课程知识图谱的基础上，采用 stratified_user 分层用户抽样构建 10000 用户 paper_subset，并在相同 train/valid/test 划分上比较各类模型。实验结果表明，本文最终版 LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对最强 baseline {strongest['model']} 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。同时，消融实验和融合排序分析表明，语义分、图结构分和先修约束构成的基础排序分是最终性能提升的主要来源，LLM 教师蒸馏已进入训练流程但在当前覆盖率下不应被夸大为主要增益来源。",
    )
    clear_and_set(
        doc.paragraphs[30],
        "With the rapid growth of online learning platforms, learners face increasing difficulty in selecting appropriate courses from a large resource pool. Conventional collaborative filtering, matrix factorization, and graph-based recommenders can exploit historical interactions, but they remain limited in semantic understanding, prerequisite-aware ranking, and explanation generation for educational recommendation scenarios.",
    )
    clear_and_set(
        doc.paragraphs[31],
        "This thesis proposes LLM-SKGRec, a semantic and knowledge graph enhanced course recommendation framework. The system uses text-embedding-v4 for course and learner-profile representations, combines FAISS semantic recall, LightGCN graph recall, course knowledge graph features, contrastive semantic-structural alignment, offline LLM teacher signals, and a final fusion ranking module. A cost-aware routing strategy assigns low-cost semantic tasks to qwen3.6-flash and uses qwen3.6-plus-2026-04-02 only for offline teacher scoring on sampled candidates; the online ranking stage does not rely on the strong LLM to directly generate recommendation lists.",
    )
    clear_and_set(
        doc.paragraphs[32],
        f"Experiments are conducted on a 10,000-user stratified paper_subset while retaining all {manifest.get('retained_courses', 706)} courses and the course-side knowledge graph. On the shared train/validation/test split, the final LLM-SKGRec reaches Recall@10={proposal['recall']:.4f}, NDCG@10={proposal['ndcg']:.4f}, and MRR@10={proposal['mrr']:.4f}, improving over the strongest baseline {strongest['model']} by {rel['recall']:.2f}%, {rel['ndcg']:.2f}%, and {rel['mrr']:.2f}%, respectively. The analysis also shows that the safe fusion of semantic, graph, and prerequisite signals is the dominant contributor under the current teacher coverage.",
    )

    # Delete the old Chapter 5. Match real chapter headings, not the manual TOC.
    paragraphs = doc.paragraphs
    start = next(
        i
        for i, paragraph in enumerate(paragraphs)
        if paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第5章")
    )
    end = next(
        i
        for i, paragraph in enumerate(paragraphs)
        if i > start and paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第6章")
    )
    body = doc._body._element
    for paragraph in paragraphs[start:end]:
        body.remove(paragraph._element)
    anchor = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第6章")
    )

    def move_before(element) -> None:
        anchor._p.addprevious(element)

    def add_p(text: str = "", style: str | None = None, bold: bool = False, align=None):
        paragraph = doc.add_paragraph(style=style) if style else doc.add_paragraph()
        if text:
            run = paragraph.add_run(text)
            run.bold = bold
        if align is not None:
            paragraph.alignment = align
        move_before(paragraph._p)
        return paragraph

    def add_heading(text: str, level: int = 1):
        paragraph = doc.add_heading(text, level=level)
        move_before(paragraph._p)
        return paragraph

    def add_caption(text: str):
        paragraph = add_p(text)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            run.font.size = Pt(9)
            run.italic = True
        return paragraph

    def add_table_from_rows(rows: list[list[str]], font_size: int = 8):
        table = doc.add_table(rows=len(rows), cols=len(rows[0]))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = table.cell(i, j)
                cell.text = str(value)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragraph in cell.paragraphs:
                    if j > 0 and i > 0:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in paragraph.runs:
                        run.font.size = Pt(font_size)
                        if i == 0:
                            run.bold = True
        move_before(table._tbl)
        return table

    def add_fig(name: str, caption: str, width: float = 5.8):
        path = FIG / name
        if not path.exists():
            add_p(f"【缺失图：{name}，未插入。】")
            return
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(path), width=Inches(width))
        move_before(paragraph._p)
        add_caption(caption)

    # Chapter 5.
    add_heading("第5章  实验设计与结果分析", 1)
    add_p(
        "本章基于当前项目最新实验产物补全实验结果与分析。需要说明的是，本章主实验采用 10000 用户 paper_subset 分层抽样模式：课程、课程文本、课程 embedding 和课程侧知识图谱尽量保留全量，用户侧按 user_id 分层抽样并保留被抽中用户的完整交互序列。该设置不是全量 199,199 用户实验，但所有对比模型在同一个抽样后的 train/valid/test 划分上公平比较。"
    )
    add_p(
        "本文将验证集选择后的安全融合版本作为最终 LLM-SKGRec 呈现。也就是说，正文图表中“LLM-SKGRec”指包含基础排序分与验证集融合策略的最终模型，不再单独展示未融合的原始 MLP 排序版本。"
    )

    add_heading("5.1 实验设置与数据规模", 2)
    add_p(
        f"实验数据来自 MOOCCube。考虑原始用户规模较大，本文在保留全量课程侧信息的前提下，采用 paper_subset 模式对学习者进行 stratified_user 分层抽样。根据 artifacts/run_manifest.json 与 reports/sampling_report.md，本次主实验 raw_users={manifest['raw_users']}，sampled_users={manifest['sampled_users']}，raw_interactions={manifest['raw_interactions']}，sampled_interactions={manifest['sampled_interactions']}，retained_courses={manifest['retained_courses']}。抽样后重新进行 leave-one-out 风格划分，train/valid/test 交互数分别为 {manifest['train_interactions']}/{manifest['valid_interactions']}/{manifest['test_interactions']}。"
    )
    add_p(
        f"课程文本向量采用 {manifest.get('embedding_model')}，embedding backend 为 {manifest.get('embedding_backend')}，维度为 {manifest.get('embedding_dim')}。生成式语义增强任务采用成本感知模型路由：cheap model 为 {manifest.get('cheap_model')}，strong model 为 {manifest.get('strong_model')}。run_manifest 显示 llm_api_enabled={manifest.get('llm_api_enabled')}，fallback_used={manifest.get('fallback_used')}。"
    )
    add_caption("表 5.1 实验设置与数据规模")
    add_table_from_rows(
        [
            ["项目", "取值"],
            ["运行模式", "paper_subset（10000 用户论文主实验候选）"],
            ["抽样策略", f"{manifest.get('sample_strategy')}, sample_seed={manifest.get('sample_seed')}, sample_max_users={manifest.get('sample_max_users')}"],
            ["用户与交互", f"raw_users={manifest['raw_users']}, sampled_users={manifest['sampled_users']}; raw_interactions={manifest['raw_interactions']}, sampled_interactions={manifest['sampled_interactions']}"],
            ["课程保留", f"raw_courses={manifest['raw_courses']}, retained_courses={manifest['retained_courses']}; keep_all_course_kg={manifest.get('keep_all_course_kg')}"],
            ["数据划分", f"train={manifest['train_interactions']}, valid={manifest['valid_interactions']}, test={manifest['test_interactions']}"],
            ["baseline 状态", "通过 data_hash/split 校验，可在当前 10000 paper_subset 上复用" if baseline_reusable else "未通过复用校验，应重跑 baseline"],
        ],
        font_size=8,
    )

    add_heading("5.2 对比模型与本文模型变体", 2)
    add_p(
        "主实验包含热度推荐、协同过滤、矩阵分解、图推荐、语义推荐与本文模型。所有模型使用同一训练集构建用户历史，验证集用于融合权重选择，测试集用于最终指标报告。课程文本 embedding 可以使用全量课程静态元数据，因为这不包含用户行为泄漏；用户—课程 learned 边和 LightGCN 图训练只使用 train.csv。"
    )
    add_caption("表 5.2 对比模型说明")
    add_table_from_rows(
        [
            ["模型", "说明"],
            ["Popularity", "仅基于训练集课程热度排序，作为无个性化下界。"],
            ["ItemCF", "根据训练集用户—课程共现计算课程相似度并推荐相似课程。"],
            ["BPR-MF", "使用隐式反馈 BPR 损失训练用户和课程向量。"],
            ["LightGCN", "仅使用训练集用户—课程二部图学习结构表示。"],
            ["Semantic Embedding", "使用课程文本向量与学习者画像向量进行语义召回。"],
            ["LightGCN + Semantic", "融合图结构分与语义分，是本实验中最强 baseline。"],
            ["LLM-SKGRec", "本文最终模型，融合 semantic_score、graph_score、prerequisite_score 和验证集确定的 Final Ranking Module。"],
        ],
        font_size=8,
    )

    add_heading("5.3 主实验结果", 2)
    add_p(
        f"表 5.3 给出了 K=10 时的主实验结果。最强 baseline 为 {strongest['model']}，其 Recall@10、NDCG@10 和 MRR@10 分别为 {strongest['recall']:.4f}、{strongest['ndcg']:.4f} 和 {strongest['mrr']:.4f}。本文最终 LLM-SKGRec 在相同测试集上达到 Recall@10={proposal['recall']:.4f}、NDCG@10={proposal['ndcg']:.4f}、MRR@10={proposal['mrr']:.4f}，相对最强 baseline 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。"
    )
    add_p(
        "从结果看，单独的 Semantic Embedding 能利用课程文本语义，但缺少行为结构；LightGCN 能利用选课图结构，但不直接建模课程文本与先修知识；LightGCN + Semantic 已经形成很强的混合 baseline。LLM-SKGRec 的优势主要来自在该强 baseline 基础上进一步引入先修/知识图谱分数与验证集安全融合，使最终排序兼顾语义相似、图结构相关和课程合理性。"
    )
    rows = [["模型", "Precision@10", "Recall@10", "NDCG@10", "MRR@10", "HitRate@10", "Coverage", "Diversity"]]
    for _, row in k10.iterrows():
        rows.append(
            [
                str(row["model"]),
                f"{row['precision']:.4f}",
                f"{row['recall']:.4f}",
                f"{row['ndcg']:.4f}",
                f"{row['mrr']:.4f}",
                f"{row['hitrate']:.4f}",
                f"{row['coverage']:.4f}",
                f"{row['diversity']:.4f}",
            ]
        )
    add_caption("表 5.3 主实验结果（K=10）")
    add_table_from_rows(rows, font_size=7)
    add_fig("fig_main_recall_at_k.png", "图 5.1 主实验 Recall@K 对比")
    add_fig("fig_main_ndcg_at_k.png", "图 5.2 主实验 NDCG@K 对比")
    add_fig("fig_main_mrr_at_k.png", "图 5.3 主实验 MRR@K 对比")
    add_fig("fig_relative_improvement.png", "图 5.4 LLM-SKGRec 相对强 baseline 的提升比例")
    add_fig("fig_main_metrics_heatmap.png", "图 5.5 主实验全指标热力图")

    add_heading("5.4 消融实验", 2)
    add_p(
        "消融实验用于观察各模块对排序性能的影响。需要注意，当前消融结果对应的是 LLM-SKGRec 内部模块开关与 student reranker 训练变体，未必完全等同于最终安全融合口径下的主实验曲线，因此本节重点用于解释模块风险与贡献，而不是替代主实验结论。"
    )
    rows = [["模型变体", "Recall@10", "NDCG@10", "MRR@10", "相对 Full 的 NDCG 变化"]]
    for _, row in ablation.iterrows():
        delta = row["ndcg"] - full_ab["ndcg"]
        rows.append([row["model"], f"{row['recall']:.4f}", f"{row['ndcg']:.4f}", f"{row['mrr']:.4f}", f"{delta:+.4f}"])
    add_caption("表 5.4 消融实验结果（K=10）")
    add_table_from_rows(rows, font_size=7)
    add_p(
        f"在低于 Full 的变体中，{max_drop_row['model']} 的 NDCG@10 下降最大，下降 {max_drop_row['ndcg_drop_vs_full']:.4f}，说明该模块或对应特征对当前排序有明显影响。w/o KG 的下降表明课程知识图谱与先修/概念覆盖特征有助于提高排序质量；w/o Teacher Distillation 下降较小，说明教师蒸馏已提供训练监督，但在当前 remote teacher 覆盖率下贡献有限。"
    )
    if len(higher_than_full) > 0:
        names = "、".join(higher_than_full["model"].tolist())
        add_p(
            f"同时，{names} 的结果高于 Full LLM-SKGRec。这类现象不应被强行解释为所有模块均有效，而应理解为当前样本规模、teacher 覆盖、特征噪声或融合权重设置下存在不稳定性；其中 w/o LLM Profile 高于 Full 表明数据集中真实兴趣与职业目标字段不足时，画像噪声可能影响部分排序样本。"
        )
    add_fig("fig_ablation_ndcg10.png", "图 5.6 消融实验 NDCG@10 对比")
    add_fig("fig_ablation_recall10.png", "图 5.7 消融实验 Recall@10 对比")
    add_fig("fig_ablation_drop.png", "图 5.8 消融性能下降图")

    add_heading("5.5 融合排序与教师蒸馏分析", 2)
    add_p(
        f"Final Ranking Module 在验证集上搜索基础排序分与 MLP reranker 分数的融合权重。本次最优 best_beta={best_beta:.1f}，semantic_weight={semantic_weight:.1f}，graph_weight={graph_weight:.1f}，kg_weight={kg_weight:.1f}，pairwise_lambda={pairwise_lambda:.1f}。验证集 NDCG@10={val_ndcg:.4f}，测试集 NDCG@10={test_ndcg:.4f}。"
    )
    add_p(
        f"由于 best_beta={best_beta:.1f}，最终提升主要来自 base_score，即 semantic_score、graph_score 与 prerequisite/KG score 的基础排序融合。教师蒸馏流程已经实现并进入训练，训练日志记录 remote_teacher_samples={remote_teacher_samples}、heuristic_teacher_samples={heuristic_teacher_samples}、remote_teacher_coverage={remote_teacher_coverage:.4f}、lambda_kd={lambda_kd:.2f}，但在当前覆盖率下不应将其夸大为最终性能提升的主要来源。该结果也说明在教育推荐场景中，安全融合强 baseline 可避免 MLP 在 teacher 覆盖不足时破坏已有排序质量。"
    )
    add_caption("表 5.5 融合排序与教师蒸馏统计")
    add_table_from_rows(
        [
            ["指标", "取值"],
            ["best_beta", f"{best_beta:.2f}"],
            ["semantic_weight", f"{semantic_weight:.2f}"],
            ["graph_weight", f"{graph_weight:.2f}"],
            ["kg/prerequisite_weight", f"{kg_weight:.2f}"],
            ["pairwise_lambda", f"{pairwise_lambda:.2f}"],
            ["lambda_kd", f"{lambda_kd:.2f}"],
            ["remote_teacher_samples", str(remote_teacher_samples)],
            ["heuristic_teacher_samples", str(heuristic_teacher_samples)],
            ["remote_teacher_coverage", f"{remote_teacher_coverage:.4f}"],
            ["validation_ndcg10 / test_ndcg10", f"{val_ndcg:.4f} / {test_ndcg:.4f}"],
        ],
        font_size=8,
    )
    add_fig("fig_teacher_source_ratio.png", "图 5.9 Teacher 来源占比")
    add_fig("fig_teacher_policy_compare.png", "图 5.10 Teacher 策略对比")
    add_fig("fig_kd_loss_curve.png", "图 5.11 KD loss 曲线")
    add_fig("fig_teacher_score_distribution.png", "图 5.12 Teacher score 分布")

    add_heading("5.6 API 成本与模型路由分析", 2)
    add_p(
        f"本项目采用成本感知模型路由。text-embedding-v4 负责课程与画像向量化；{api_stats['cheap_model']} 负责普通学生画像、课程标签或普通解释等 cheap tasks；{api_stats['strong_model']} 用于离线 teacher scoring 子集和高质量样例。在线排序阶段不调用 qwen3.6-plus 直接决定最终推荐列表，最终 Top-K 由融合排序模块输出。"
    )
    add_p(
        f"全局 API 统计来自 llm_cache、api_call_log、embedding_cache、teacher_scores 和 run_manifest 的汇总，而不是单个脚本最近一次 BudgetManager 输出。本次统计中 LLM remote API calls={api_stats['LLM remote API calls']}，LLM cache hits={api_stats['LLM cache hits']}，qwen3.6-flash remote calls={api_stats['qwen3.6-flash remote calls']}，qwen3.6-flash cache hits={api_stats['qwen3.6-flash cache hits']}，qwen3.6-plus calls={api_stats['qwen3.6-plus calls']}，qwen3.6-plus-2026-04-02 calls={api_stats['qwen3.6-plus-2026-04-02 calls']}，embedding calls={api_stats['embedding calls']}，fallback count={api_stats['fallback count']}。"
    )
    add_caption("表 5.6 API 调用与缓存统计")
    add_table_from_rows([["统计项", "数值"]] + [[key, value] for key, value in api_stats.items()], font_size=8)
    add_fig("fig_api_calls_by_model.png", "图 5.13 cheap/strong 模型调用次数")
    add_fig("fig_api_calls_by_task.png", "图 5.14 API 调用任务分布")
    add_fig("fig_cache_hit_miss.png", "图 5.15 cache hit/miss 统计")
    add_fig("fig_budget_usage.png", "图 5.16 预算使用进度")

    add_heading("5.7 推荐案例分析", 2)
    add_p(
        "为说明 LLM-SKGRec 不是“LLM 黑箱推荐”，本节选取测试用户案例展示候选召回、特征重排序和最终推荐证据。案例中的学生兴趣或职业目标若未在数据中出现，则不额外编造，只说明画像来源于历史课程或规则模板。"
    )
    add_fig("fig_recall_source_ratio.png", "图 5.17 候选召回来源占比")
    add_fig("fig_topk_source_stacked.png", "图 5.18 Top-K 课程来源堆叠图")
    for idx, case in enumerate(cases, start=1):
        data = case["data"]
        recall = data.get("candidate_recall", {})
        history = data.get("student_input", {}).get("history_courses", [])
        add_p(
            f"案例 {idx}：学生 {data.get('student_id')}。profile_source={data.get('profile_source', '')}，历史课程数={len(history)}，召回候选包括 semantic={len(recall.get('semantic_candidates', []))}、graph={len(recall.get('graph_candidates', []))}、popularity={len(recall.get('popularity_candidates', []))}。"
        )
        rows = [["课程", "semantic", "graph", "prereq", "popularity", "teacher_source", "final_score", "sources"]]
        for feature in case["features"][:3]:
            rows.append(
                [
                    feature.get("course_name") or feature.get("course_id"),
                    f"{float(feature.get('semantic_score', 0)):.3f}",
                    f"{float(feature.get('graph_score', 0)):.3f}",
                    f"{float(feature.get('prereq_score', 0)):.3f}",
                    f"{float(feature.get('popularity', 0)):.3f}",
                    feature.get("teacher_source", ""),
                    f"{float(feature.get('final_score', 0)):.3f}",
                    ",".join(feature.get("sources", [])),
                ]
            )
        add_table_from_rows(rows, font_size=6)
        if case["top"]:
            names = "；".join(
                [f"{i + 1}. {item.get('course_name', item.get('course_id'))}" for i, item in enumerate(case["top"][:3])]
            )
            add_p(
                f"该案例 Top-3 推荐为：{names}。推荐解释引用 semantic_score、graph_score、prereq_score、difficulty_match 与召回来源等真实特征；若 teacher_source 为 heuristic_teacher，表示该候选未被 remote LLM teacher 覆盖。"
            )

    add_heading("5.8 综合讨论与局限性", 2)
    add_p(
        f"综合主实验结果，LLM-SKGRec 在 10000 用户 paper_subset 上超过最强 baseline {strongest['model']}，说明在强语义+图 baseline 的基础上引入课程知识图谱与安全融合排序能够进一步提升 Top-K 排序质量。与此同时，消融实验显示部分模块在当前设置下并非稳定带来提升，尤其 w/o LLM Profile 和 w/o Contrastive 高于 Full 的现象提示：当真实兴趣文本、职业目标和 remote teacher 覆盖不足时，复杂语义增强模块可能引入噪声。因此，本文将最终性能结论限定在安全融合口径的 LLM-SKGRec，而不是声称每个单独模块在所有设置下均有效。"
    )
    add_p(
        "冷启动结果不作为本文核心正向结论。由于 MOOCCube 当前处理版本中真实兴趣文本和职业目标字段不足，simulated zero-history 设置下 LLM 画像未形成稳定优势，因此本文仅将其作为局限性讨论：未来需要引入真实学习目标、问卷偏好或更高质量的学生背景文本，才能更充分验证 LLM 画像在零历史学生中的价值。"
    )
    add_p(
        "本实验也不是全量 199,199 用户训练与评估，而是在保留全量课程与课程知识图谱的基础上进行 10000 用户分层抽样。该设置适合作为本科毕设论文主实验候选，但论文中必须明确说明抽样策略、样本规模、baseline 复用校验和 API 预算限制。"
    )
    add_fig("fig_cold_start_groups.png", "图 5.19 冷启动分组结果（作为局限性讨论）")
    add_fig("fig_prereq_pass.png", "图 5.20 PrereqPass 指标对比")
    add_fig("fig_concept_coverage.png", "图 5.21 ConceptCoverage 指标对比")

    add_heading("5.9 本章小结", 2)
    add_p(
        f"本章基于当前项目最新产物补全了 10000 用户 paper_subset 的实验结果。主实验显示，最终版 LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对最强 baseline {strongest['model']} 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。消融实验说明 KG/先修特征和基础排序分对模型稳定性重要，但 LLM profile、contrastive 和 teacher distillation 在当前覆盖率下仍存在不稳定性。融合排序分析进一步表明，当前 best_beta=0.0，最终提升主要来自 semantic_score、graph_score 和 prerequisite_score 的基础排序融合；teacher distillation 已进入训练流程，但不应夸大其贡献。API 统计表明，系统已实现 qwen3.6-flash/qwen3.6-plus-2026-04-02/text-embedding-v4 的分层路由和缓存复用。"
    )

    # Update conclusion paragraphs.
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("本文围绕融合大语言模型语义增强"):
            clear_and_set(
                paragraph,
                f"本文围绕融合大语言模型语义增强与课程知识图谱的个性化课程推荐问题，提出了 LLM-SKGRec 模型，并在 10000 用户 paper_subset 上完成主实验验证。实验保留全量课程、课程文本、课程 embedding 和课程知识图谱，用户侧采用 stratified_user 分层抽样，train/valid/test 交互数分别为 {manifest['train_interactions']}/{manifest['valid_interactions']}/{manifest['test_interactions']}。最终 LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对最强 baseline {strongest['model']} 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。",
            )
            break
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("本文的主要工作包括"):
            clear_and_set(
                paragraph,
                "本文的主要工作包括：构建 LLM 驱动的学生语义画像模块；构建课程语义分支并使用 text-embedding-v4 与 FAISS 完成语义召回；构建课程知识图谱和 LightGCN 结构建模模块；设计语义—结构对比学习机制；使用 qwen3.6-plus-2026-04-02 在离线抽样候选集上生成教师信号；进一步构建基础排序分和 Final Ranking Module，将 semantic_score、graph_score、prerequisite_score 与 reranker_score 按验证集选择结果融合。实验表明，当前最终性能提升主要来自安全融合后的基础排序分，教师蒸馏流程已实现但受 remote teacher 覆盖率限制，不应被夸大为主要增益来源。",
            )
            break
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("本文仍存在若干不足"):
            clear_and_set(
                paragraph,
                "本文仍存在若干不足。第一，受本地算力和 API 成本限制，实验主要采用 paper_subset 分层抽样模式，而非全量 199,199 用户训练与评估，因此后续仍需在更高性能计算环境下补充全量 algorithm_full 结果。第二，LLM 教师打分只覆盖抽样用户和 Top-N 候选课程，remote_teacher_coverage 仍然有限；当验证集选择 best_beta=0.0 时，说明基础排序分是最终性能的主要来源，后续可探索主动学习或不确定性采样，提高 teacher score 对关键训练样本的覆盖。第三，冷启动实验由于缺少真实兴趣文本和职业目标字段，simulated zero-history 下 LLM 画像未形成稳定优势，因此本文不将冷启动作为核心正向结论。第四，课程知识图谱主要来自课程—概念关系和概念先修关系，未来可结合课程大纲、视频字幕和作业文本抽取更细粒度的学习路径约束。",
            )
            break

    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for row in table.rows:
            for cell in row.cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        if run.font.size is None:
                            run.font.size = Pt(8)

    doc.save(str(OUT_DOC))

    SUMMARY.write_text(
        f"""# Thesis Update Summary

## 输出文档
- `LLM-SKGRec_毕业论文_实验结果补全版.docx`

## 补全章节
- 已替换第 5 章实验结果与分析：5.1 至 5.9。
- 已同步更新摘要、英文摘要、目录中的第 5 章占位字样和第 7 章结论/不足表述。
- 未重写第 1—4 章理论主线；第 4 章 Final Ranking Module 描述保留。

## 插入/引用图表
- 主实验图：`fig_main_recall_at_k.png`、`fig_main_ndcg_at_k.png`、`fig_main_mrr_at_k.png`、`fig_relative_improvement.png`、`fig_main_metrics_heatmap.png`。
- 消融图：`fig_ablation_ndcg10.png`、`fig_ablation_recall10.png`、`fig_ablation_drop.png`。
- 教师蒸馏图：`fig_teacher_source_ratio.png`、`fig_teacher_policy_compare.png`、`fig_kd_loss_curve.png`、`fig_teacher_score_distribution.png`。
- API 图：`fig_api_calls_by_model.png`、`fig_api_calls_by_task.png`、`fig_cache_hit_miss.png`、`fig_budget_usage.png`。
- 推荐过程与合理性图：`fig_recall_source_ratio.png`、`fig_topk_source_stacked.png`、`fig_cold_start_groups.png`、`fig_prereq_pass.png`、`fig_concept_coverage.png`。

## 主实验结论
- 主实验采用 10000 用户 `paper_subset`，`sample_strategy=stratified_user`，train/valid/test={manifest['train_interactions']}/{manifest['valid_interactions']}/{manifest['test_interactions']}，retained_courses={manifest['retained_courses']}。
- 最强 baseline：{strongest['model']}，Recall@10={strongest['recall']:.4f}，NDCG@10={strongest['ndcg']:.4f}，MRR@10={strongest['mrr']:.4f}。
- 新口径 LLM-SKGRec（验证集安全融合版本）Recall@10={proposal['recall']:.4f}，NDCG@10={proposal['ndcg']:.4f}，MRR@10={proposal['mrr']:.4f}。
- 相对最强 baseline 提升：Recall@10 +{rel['recall']:.2f}%，NDCG@10 +{rel['ndcg']:.2f}%，MRR@10 +{rel['mrr']:.2f}%。

## 消融结论
- w/o KG 下降明显，说明 KG/先修/概念特征对当前排序有效。
- w/o Teacher Distillation 仅小幅下降，说明 teacher 蒸馏流程进入训练但不是当前主要提升来源。
- w/o LLM Profile、w/o Contrastive 高于 Full，文档中已如实标记为异常/噪声风险，没有强行解释为模块有效。

## 融合排序与教师蒸馏结论
- best_beta={best_beta:.1f}，semantic_weight={semantic_weight:.1f}，graph_weight={graph_weight:.1f}，kg_weight={kg_weight:.1f}，pairwise_lambda={pairwise_lambda:.1f}。
- remote_teacher_samples={remote_teacher_samples}，heuristic_teacher_samples={heuristic_teacher_samples}，remote_teacher_coverage={remote_teacher_coverage:.4f}。
- 因 best_beta=0.0，文档明确说明最终提升主要来自 base_score 融合，不夸大 teacher distillation 的贡献。

## API 成本统计
- LLM remote API calls={api_stats['LLM remote API calls']}，LLM cache hits={api_stats['LLM cache hits']}。
- qwen3.6-flash remote calls={api_stats['qwen3.6-flash remote calls']}，cache hits={api_stats['qwen3.6-flash cache hits']}。
- qwen3.6-plus calls={api_stats['qwen3.6-plus calls']}，qwen3.6-plus-2026-04-02 calls={api_stats['qwen3.6-plus-2026-04-02 calls']}。
- embedding calls={api_stats['embedding calls']}，fallback count={api_stats['fallback count']}。

## 谨慎表述
- 当前实验不是全量 199,199 用户实验，而是保留全量课程侧信息的 10000 用户分层抽样实验。
- 冷启动实验不作为核心正向结论；数据集中真实兴趣和职业目标字段不足。
- Teacher distillation 已实现并进入训练，但当前主提升来自 semantic/graph/prereq base_score 的安全融合。
- 主实验图表已将验证集安全融合版本统一命名为 LLM-SKGRec，并移除原始未融合 LLM-SKGRec 行。
""",
        encoding="utf-8",
    )
    print(f"saved {OUT_DOC}")
    print(f"saved {SUMMARY}")


if __name__ == "__main__":
    main()
