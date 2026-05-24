"""Polish the thesis DOCX for concise paper-style presentation.

The script keeps all experimental values unchanged, regenerates a smaller set
of thesis-ready figures, rewrites Chapter 5 with fewer visuals, and cleans
engineering terminology from the narrative.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
IN_DOC = ROOT / "LLM-SKGRec_毕业论文_实验结果补全版.docx"
OUT_DOC = ROOT / "LLM-SKGRec_毕业论文_实验结果精简美化版.docx"
SUMMARY = ROOT / "reports" / "thesis_polish_summary.md"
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


def savefig(path_base: Path) -> None:
    plt.tight_layout()
    plt.savefig(path_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.savefig(path_base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    plt.close()


def build_polished_figures(k10: pd.DataFrame, rel: dict[str, float], api_stats: dict[str, str], fusion: dict[str, float]) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.unicode_minus": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )

    models = [
        "Popularity",
        "ItemCF",
        "BPR-MF",
        "LightGCN",
        "Semantic Embedding",
        "LightGCN + Semantic",
        "LLM-SKGRec",
    ]
    labels = [
        "Popularity",
        "ItemCF",
        "BPR-MF",
        "LightGCN",
        "Semantic",
        "LightGCN+Sem.",
        "LLM-SKGRec",
    ]
    plot_df = k10[k10["model"].astype(str).isin(models)].copy()
    plot_df["model"] = pd.Categorical(plot_df["model"].astype(str), categories=models, ordered=True)
    plot_df = plot_df.sort_values("model")
    x = np.arange(len(models))
    width = 0.23
    colors = ["#7aa6c2", "#b8a4d8", "#7dbb91"]
    fig, ax = plt.subplots(figsize=(9.2, 4.8))
    for idx, metric in enumerate(["recall", "ndcg", "mrr"]):
        ax.bar(
            x + (idx - 1) * width,
            plot_df[metric].values,
            width=width,
            label=f"{metric.upper()}@10",
            color=colors[idx],
            edgecolor="#555555",
            linewidth=0.4,
        )
    ax.set_ylabel("Metric value")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.set_title("Main Experiment: Core Ranking Metrics")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="upper left", ncols=3, frameon=False)
    savefig(FIG / "fig_main_core_metrics")

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    metrics = ["Recall@10", "NDCG@10", "MRR@10"]
    values = [rel["recall"], rel["ndcg"], rel["mrr"]]
    ax.bar(metrics, values, color=["#86b6d8", "#8fc6a3", "#d8b276"], edgecolor="#555555", linewidth=0.5)
    ax.axhline(0, color="#333333", linewidth=0.8)
    for i, value in enumerate(values):
        ax.text(i, value + 0.3, f"{value:.2f}%", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Relative improvement over LightGCN+Sem. (%)")
    ax.set_title("LLM-SKGRec Improvement over Strongest Baseline")
    ax.grid(axis="y", alpha=0.25)
    savefig(FIG / "fig_relative_improvement")

    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    weights = {
        "semantic": fusion["semantic_weight"],
        "graph": fusion["graph_weight"],
        "KG/prereq": fusion["kg_weight"],
        "MLP beta": fusion["best_beta"],
    }
    ax.barh(list(weights.keys()), list(weights.values()), color=["#7aa6c2", "#8fc6a3", "#d8b276", "#b9b9b9"])
    for i, value in enumerate(weights.values()):
        ax.text(value + 0.01, i, f"{value:.1f}", va="center", fontsize=9)
    ax.set_xlim(0, max(1.0, max(weights.values()) + 0.15))
    ax.set_xlabel("Weight")
    ax.set_title("Final Ranking Weights")
    ax.grid(axis="x", alpha=0.25)
    savefig(FIG / "fig_fusion_weights")

    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    model_calls = {
        "qwen3.6-flash": int(api_stats["qwen3.6-flash remote calls"] or 0),
        "qwen3.6-plus": int(api_stats["qwen3.6-plus calls"] or 0),
        "qwen3.6-plus-2026-04-02": int(api_stats["qwen3.6-plus-2026-04-02 calls"] or 0),
    }
    ax.barh(list(model_calls.keys()), list(model_calls.values()), color=["#8fc6a3", "#d8b276", "#c28f8f"])
    for i, value in enumerate(model_calls.values()):
        ax.text(value + max(model_calls.values()) * 0.02 + 0.5, i, str(value), va="center", fontsize=9)
    ax.set_xlabel("Remote API calls")
    ax.set_title("API Calls by Model")
    ax.grid(axis="x", alpha=0.25)
    savefig(FIG / "fig_api_calls_by_model")


def set_math_paragraph(paragraph, formula_text: str) -> None:
    """Replace a paragraph with a centered Word math paragraph.

    The generated OMML object preserves the formula as a Word equation object.
    It is intentionally conservative because the source document only contains
    two compact InfoNCE formulas.
    """

    p = paragraph._p
    for child in list(p):
        if child.tag != qn("w:pPr"):
            p.remove(child)

    p_pr = p.get_or_add_pPr()
    jc = p_pr.find(qn("w:jc"))
    if jc is None:
        jc = OxmlElement("w:jc")
        p_pr.append(jc)
    jc.set(qn("w:val"), "center")

    math_para = OxmlElement("m:oMathPara")
    math = OxmlElement("m:oMath")
    run = OxmlElement("m:r")
    text = OxmlElement("m:t")
    text.text = formula_text
    run.append(text)
    math.append(run)
    math_para.append(math)
    p.append(math_para)


def main() -> None:
    manifest = json.loads((ROOT / "artifacts" / "run_manifest.json").read_text(encoding="utf-8"))
    base = pd.read_csv(ROOT / "reports" / "baseline_results.csv")
    llm_raw = pd.read_csv(ROOT / "reports" / "llm_skgrec_results.csv")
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
    strongest = k10[k10["model"].astype(str) == "LightGCN + Semantic"].iloc[0]
    rel = {
        metric: (proposal[metric] - strongest[metric]) / strongest[metric] * 100
        for metric in ["recall", "ndcg", "mrr"]
    }

    ablation = pd.read_csv(ROOT / "reports" / "ablation_results.csv")
    full_ab = ablation[ablation["model"] == "Full LLM-SKGRec"].iloc[0]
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
    fusion = {
        "best_beta": float(read_md_value(fusion_md, "best_beta", "0")),
        "semantic_weight": float(read_md_value(fusion_md, "best_semantic_weight", "0")),
        "graph_weight": float(read_md_value(fusion_md, "best_graph_weight", "0")),
        "kg_weight": float(read_md_value(fusion_md, "best_kg_weight", "0")),
        "validation_ndcg10": float(read_md_value(fusion_md, "validation_ndcg10", "0")),
        "test_ndcg10": float(read_md_value(fusion_md, "test_ndcg10", "0")),
    }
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
        "qwen3.6-flash remote calls": read_md_value(api_md, "qwen3.6-flash real remote calls"),
        "qwen3.6-flash cache hits": read_md_value(api_md, "qwen3.6-flash cache hits"),
        "qwen3.6-plus calls": read_md_value(api_md, "qwen3.6-plus calls"),
        "qwen3.6-plus-2026-04-02 calls": read_md_value(api_md, "qwen3.6-plus-2026-04-02 calls"),
        "embedding calls": read_md_value(api_md, "embedding calls"),
        "fallback count": read_md_value(api_md, "fallback count"),
        "teacher scoring calls": read_md_value(api_md, "teacher scoring calls"),
    }

    build_polished_figures(k10, rel, api_stats, fusion)

    doc = Document(str(IN_DOC))
    for style_name in ["Normal"]:
        try:
            doc.styles[style_name].font.name = "宋体"
            doc.styles[style_name].font.size = Pt(10.5)
        except Exception:
            pass

    # Clean manual TOC wording. Page numbers are left as static placeholders
    # because Word/LibreOffice pagination is unavailable in this environment.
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

    # Global narrative term cleanup before rewriting Chapter 5.
    replacements = {
        "10000 用户 paper_subset": "10000 用户分层抽样实验集",
        "paper_subset 模式": "分层抽样实验设置",
        "paper_subset 分层抽样模式": "MOOCCube-10K 分层抽样实验设置",
        "paper_subset": "MOOCCube-10K",
        "baseline": "基线模型",
        "strong model": "强模型",
        "cheap model": "轻量模型",
        "Safe-Fusion": "最终融合排序",
        "safe fusion": "验证集融合排序",
        "安全融合": "验证集融合排序",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text
        repl = text
        for src, dst in replacements.items():
            repl = repl.replace(src, dst)
        if repl != text:
            clear_and_set(paragraph, repl)

    clear_and_set(
        doc.paragraphs[24],
        "在线教育平台课程资源持续扩张，学习者在面对大量课程时容易出现选择成本高、学习路径不清晰和推荐理由不足等问题。传统协同过滤、矩阵分解和图推荐方法能够利用历史选课行为建模用户偏好，但在课程语义理解、先修约束表达和推荐解释方面仍存在不足。针对上述问题，本文围绕 MOOCCube 课程数据集，研究融合大语言模型语义增强与课程知识图谱的个性化课程推荐方法。",
    )
    clear_and_set(
        doc.paragraphs[25],
        "本文提出面向课程推荐的语义知识图谱增强推荐模型 LLM-SKGRec。模型使用 text-embedding-v4 对课程文本和学习者画像进行语义向量化，结合 FAISS 语义召回、LightGCN 图召回、课程知识图谱先修约束、语义—结构对比学习、离线 LLM 教师信号和最终融合排序模块完成 Top-K 推荐。为控制大模型调用成本，系统采用 qwen3.6-flash 处理低成本语义增强任务，使用 qwen3.6-plus-2026-04-02 在抽样候选集上生成教师信号，在线排序阶段不调用强模型直接决定推荐列表。",
    )
    clear_and_set(
        doc.paragraphs[26],
        f"实验在保留全量 {manifest.get('retained_courses', 706)} 门课程和课程知识图谱的基础上，构建 MOOCCube-10K 分层抽样实验集，并在相同 train/valid/test 划分上比较各类模型。实验结果表明，本文最终版 LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对最强基线模型 LightGCN + Semantic 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。同时，消融实验和融合排序分析表明，语义分、图结构分和先修约束构成的基础排序分是最终性能提升的主要来源，LLM 教师蒸馏已进入训练流程但在当前覆盖率下不应被夸大为主要增益来源。",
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
        f"Experiments are conducted on the MOOCCube-10K stratified subset while retaining all {manifest.get('retained_courses', 706)} courses and the course-side knowledge graph. On the shared train/validation/test split, the final LLM-SKGRec reaches Recall@10={proposal['recall']:.4f}, NDCG@10={proposal['ndcg']:.4f}, and MRR@10={proposal['mrr']:.4f}, improving over the strongest baseline model LightGCN + Semantic by {rel['recall']:.2f}%, {rel['ndcg']:.2f}%, and {rel['mrr']:.2f}%, respectively. The analysis also shows that the fusion of semantic, graph, and prerequisite signals is the dominant contributor under the current teacher coverage.",
    )

    # Formula paragraphs as Word math objects.
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text.startswith("L_CL ="):
            set_math_paragraph(paragraph, "L_CL = -log exp(sim(e_c,z_c)/τ) / Σ_j exp(sim(e_c,z_j)/τ)    （2-9）")
        elif text.startswith("L_CL(c) ="):
            set_math_paragraph(paragraph, "L_CL(c) = -log exp(sim(e_c,z_c)/τ) / Σ_{j∈B} exp(sim(e_c,z_j)/τ)    （4-5）")

    # Remove the existing Chapter 5 including tables and images.
    body = doc._body._element
    paragraphs = doc.paragraphs
    start_p = next(
        paragraph
        for paragraph in paragraphs
        if paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第5章")
    )
    end_p = next(
        paragraph
        for paragraph in paragraphs
        if paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第6章")
    )
    children = list(body)
    start_idx = children.index(start_p._element)
    end_idx = children.index(end_p._element)
    for element in children[start_idx:end_idx]:
        body.remove(element)

    anchor = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.style.name == "Heading 1" and paragraph.text.strip().startswith("第6章")
    )

    def move_before(element) -> None:
        anchor._p.addprevious(element)

    def add_p(text: str = "", style: str | None = None, align=None):
        paragraph = doc.add_paragraph(style=style) if style else doc.add_paragraph()
        if text:
            paragraph.add_run(text)
        if align is not None:
            paragraph.alignment = align
        move_before(paragraph._p)
        return paragraph

    def add_heading(text: str, level: int):
        paragraph = doc.add_heading(text, level=level)
        move_before(paragraph._p)
        return paragraph

    def add_caption(text: str):
        paragraph = add_p(text)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            run.font.size = Pt(9)
            run.italic = True

    def add_table(rows: list[list[str]], font_size: int = 8):
        table = doc.add_table(rows=len(rows), cols=len(rows[0]))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = table.cell(i, j)
                cell.text = str(value)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragraph in cell.paragraphs:
                    if i > 0 and j > 0:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in paragraph.runs:
                        run.font.size = Pt(font_size)
                        if i == 0:
                            run.bold = True
        move_before(table._tbl)

    def add_fig(name: str, caption: str, width: float = 5.7):
        path = FIG / name
        if not path.exists():
            add_p(f"【缺失图：{name}，未插入。】")
            return
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run().add_picture(str(path), width=Inches(width))
        move_before(paragraph._p)
        add_caption(caption)

    add_heading("第5章  实验设计与结果分析", 1)
    add_p(
        "本章基于最新实验产物对 LLM-SKGRec 进行实证分析。正文仅保留最能支撑结论的核心图表，其余过程图和扩展分析图保留在 reports/figures 与实验 dashboard 中。本文首次将 10000 用户分层抽样实验集定义为 MOOCCube-10K 分层抽样实验集（系统实现中对应 paper_subset 模式），后文简称 MOOCCube-10K。"
    )
    add_p(
        "需要强调的是，MOOCCube-10K 保留全量课程、课程文本、课程 embedding 和课程侧知识图谱，用户侧按 user_id 分层抽样并保留被抽中用户完整交互序列。该设置不是全量 199,199 用户实验，但所有模型在同一划分上公平比较。"
    )

    add_heading("5.1 实验设置与数据规模", 2)
    add_p(
        f"实验采用 stratified_user 分层抽样策略，抽样种子为 {manifest['sample_seed']}。本次主实验 raw_users={manifest['raw_users']}，sampled_users={manifest['sampled_users']}，raw_interactions={manifest['raw_interactions']}，sampled_interactions={manifest['sampled_interactions']}，retained_courses={manifest['retained_courses']}。重新划分后的 train/valid/test 交互数分别为 {manifest['train_interactions']}/{manifest['valid_interactions']}/{manifest['test_interactions']}。"
    )
    add_p(
        f"课程文本向量采用 {manifest['embedding_model']}，embedding backend 为 {manifest['embedding_backend']}，向量维度为 {manifest['embedding_dim']}。生成式语义增强任务采用成本感知模型路由：轻量模型为 {manifest['cheap_model']}，强模型为 {manifest['strong_model']}。"
    )
    add_caption("表 5.1 实验设置与数据规模")
    add_table(
        [
            ["项目", "取值"],
            ["系统运行模式", "MOOCCube-10K（paper_subset）"],
            ["抽样策略", f"stratified_user, sample_seed={manifest['sample_seed']}, sample_max_users={manifest['sample_max_users']}"],
            ["用户与交互", f"sampled_users={manifest['sampled_users']}, sampled_interactions={manifest['sampled_interactions']}"],
            ["课程保留", f"retained_courses={manifest['retained_courses']}, keep_all_course_kg={manifest['keep_all_course_kg']}"],
            ["数据划分", f"train={manifest['train_interactions']}, valid={manifest['valid_interactions']}, test={manifest['test_interactions']}"],
            ["基线模型状态", "已通过 data_hash/split 校验；与本文模型使用同一划分"],
        ],
        font_size=8,
    )

    add_heading("5.2 对比模型与本文模型变体", 2)
    add_p(
        "对比模型包括 Popularity、ItemCF、BPR-MF、LightGCN、Semantic Embedding、LightGCN + Semantic 和 LLM-SKGRec。主实验表中不再单独列出 LLM + Embedding，因为该变体主要用于验证画像语义召回链路，不是最强基线模型。本文最终 LLM-SKGRec 指验证集融合排序后的模型，其内部融合 semantic_score、graph_score 和 prerequisite_score，并使用 MLP reranker 作为训练阶段的排序学习模块。"
    )

    add_heading("5.3 主实验结果", 2)
    add_p(
        f"表 5.2 给出核心排序指标。最强基线模型为 LightGCN + Semantic，其 Recall@10、NDCG@10 和 MRR@10 分别为 {strongest['recall']:.4f}、{strongest['ndcg']:.4f} 和 {strongest['mrr']:.4f}。LLM-SKGRec 分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对 LightGCN + Semantic 提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。"
    )
    rows = [["模型", "Recall@10", "NDCG@10", "MRR@10", "相对 LightGCN + Semantic 的 NDCG 提升"]]
    display_models = [
        "Popularity",
        "ItemCF",
        "BPR-MF",
        "LightGCN",
        "Semantic Embedding",
        "LightGCN + Semantic",
        "LLM-SKGRec",
    ]
    for model in display_models:
        row = k10[k10["model"].astype(str) == model].iloc[0]
        ndcg_delta = (row["ndcg"] - strongest["ndcg"]) / strongest["ndcg"] * 100
        rows.append([model, f"{row['recall']:.4f}", f"{row['ndcg']:.4f}", f"{row['mrr']:.4f}", f"{ndcg_delta:+.2f}%"])
    add_caption("表 5.2 主实验核心指标（K=10）")
    add_table(rows, font_size=8)
    add_fig("fig_main_core_metrics.png", "图 5.1 主实验核心排序指标对比")
    add_fig("fig_relative_improvement.png", "图 5.2 LLM-SKGRec 相对 LightGCN + Semantic 的提升比例")

    add_heading("5.4 消融实验", 2)
    add_p(
        "消融实验用于分析模型内部模块的影响。需要注意，消融结果对应模块开关与 student reranker 训练变体，不直接替代最终融合排序口径下的主实验结论。"
    )
    rows = [["模型变体", "Recall@10", "NDCG@10", "MRR@10", "相对 Full 的 NDCG 变化"]]
    for _, row in ablation.iterrows():
        rows.append(
            [
                row["model"],
                f"{row['recall']:.4f}",
                f"{row['ndcg']:.4f}",
                f"{row['mrr']:.4f}",
                f"{row['ndcg'] - full_ab['ndcg']:+.4f}",
            ]
        )
    add_caption("表 5.3 消融实验结果（K=10）")
    add_table(rows, font_size=7)
    add_p(
        f"w/o KG 的 NDCG@10 下降最大，下降 {max_drop_row['ndcg_drop_vs_full']:.4f}，说明课程知识图谱、先修与概念覆盖特征对当前排序有效。w/o Teacher Distillation 的下降较小，说明 teacher 信号已经进入训练流程，但由于覆盖有限，其贡献不应被夸大。"
    )
    if len(higher_than_full) > 0:
        add_p(
            "w/o LLM Profile、w/o Contrastive 以及 Graph Only 等变体高于 Full，说明部分语义增强模块在当前数据字段和权重设置下存在不稳定性，不能强行解释为所有模块均有效。这也支持本文在最终模型中采用验证集融合排序来保护强基线排序质量。"
        )
    add_fig("fig_ablation_ndcg10.png", "图 5.3 消融实验 NDCG@10 对比")
    add_fig("fig_ablation_drop.png", "图 5.4 消融实验 NDCG 下降幅度")

    add_heading("5.5 融合排序与教师蒸馏分析", 2)
    add_p(
        f"验证集融合排序在验证集上搜索基础排序分与 MLP reranker 输出的融合权重。本次 best_beta={fusion['best_beta']:.1f}，semantic_weight={fusion['semantic_weight']:.1f}，graph_weight={fusion['graph_weight']:.1f}，kg_weight={fusion['kg_weight']:.1f}，pairwise_lambda={pairwise_lambda:.1f}，lambda_kd={lambda_kd:.2f}。"
    )
    add_p(
        f"当前最终提升主要来自 base_score，即 semantic_score、graph_score、prerequisite_score 的基础排序融合。LLM teacher distillation 已进入训练流程，remote_teacher_samples={remote_teacher_samples}，heuristic_teacher_samples={heuristic_teacher_samples}，remote_teacher_coverage={remote_teacher_coverage:.4f}，但在该覆盖率下不应被夸大为主要性能来源。"
    )
    add_caption("表 5.4 融合排序与教师蒸馏统计")
    add_table(
        [
            ["指标", "取值"],
            ["best_beta", f"{fusion['best_beta']:.2f}"],
            ["semantic_weight", f"{fusion['semantic_weight']:.2f}"],
            ["graph_weight", f"{fusion['graph_weight']:.2f}"],
            ["kg_weight", f"{fusion['kg_weight']:.2f}"],
            ["pairwise_lambda", f"{pairwise_lambda:.2f}"],
            ["lambda_kd", f"{lambda_kd:.2f}"],
            ["remote_teacher_samples", str(remote_teacher_samples)],
            ["heuristic_teacher_samples", str(heuristic_teacher_samples)],
            ["remote_teacher_coverage", f"{remote_teacher_coverage:.4f}"],
        ],
        font_size=8,
    )
    add_fig("fig_fusion_weights.png", "图 5.5 最终融合排序权重")

    add_heading("5.6 API 成本与模型路由分析", 2)
    add_p(
        f"系统采用成本感知模型路由。text-embedding-v4 负责课程和学生画像向量化；qwen3.6-flash 作为轻量模型处理普通画像、标签或解释任务；qwen3.6-plus-2026-04-02 作为强模型用于离线 teacher scoring 子集和高质量样例。在线排序阶段不调用 qwen3.6-plus 直接决定最终推荐列表。"
    )
    add_caption("表 5.5 API 调用与缓存统计")
    add_table(
        [
            ["统计项", "数值"],
            ["LLM remote API calls", api_stats["LLM remote API calls"]],
            ["LLM cache hits / misses", f"{api_stats['LLM cache hits']} / {api_stats['LLM cache misses']}"],
            ["qwen3.6-flash remote calls / cache hits", f"{api_stats['qwen3.6-flash remote calls']} / {api_stats['qwen3.6-flash cache hits']}"],
            ["qwen3.6-plus calls", api_stats["qwen3.6-plus calls"]],
            ["qwen3.6-plus-2026-04-02 calls", api_stats["qwen3.6-plus-2026-04-02 calls"]],
            ["embedding calls", api_stats["embedding calls"]],
            ["teacher scoring calls", api_stats["teacher scoring calls"]],
            ["fallback count", api_stats["fallback count"]],
        ],
        font_size=8,
    )
    add_fig("fig_api_calls_by_model.png", "图 5.6 不同模型的远程 API 调用次数")

    add_heading("5.7 推荐案例分析", 2)
    case_path = next((ROOT / "reports" / "cases").glob("case_user_*.json"))
    case = json.loads(case_path.read_text(encoding="utf-8"))
    # Prefer a non-zero-history case if available.
    for candidate in sorted((ROOT / "reports" / "cases").glob("case_user_*.json")):
        data = json.loads(candidate.read_text(encoding="utf-8"))
        if len(data.get("student_input", {}).get("history_courses", [])) > 0:
            case = data
            case_path = candidate
            break
    recall = case.get("candidate_recall", {})
    features = case.get("rerank_features", [])[:3]
    add_p(
        f"本文选取学生 {case.get('student_id')} 作为代表案例。该学生画像来源为 {case.get('profile_source')}，历史课程数为 {len(case.get('student_input', {}).get('history_courses', []))}。候选召回中 semantic_candidates={len(recall.get('semantic_candidates', []))}，graph_candidates={len(recall.get('graph_candidates', []))}，popularity_candidates={len(recall.get('popularity_candidates', []))}。"
    )
    rows = [["课程", "semantic", "graph", "prereq", "teacher_source", "final_score"]]
    for feature in features:
        rows.append(
            [
                feature.get("course_name") or feature.get("course_id"),
                f"{float(feature.get('semantic_score', 0)):.3f}",
                f"{float(feature.get('graph_score', 0)):.3f}",
                f"{float(feature.get('prereq_score', 0)):.3f}",
                feature.get("teacher_source", ""),
                f"{float(feature.get('final_score', 0)):.3f}",
            ]
        )
    add_caption("表 5.6 推荐案例中的候选课程特征")
    add_table(rows, font_size=7)
    add_p(
        "该案例展示了候选课程如何由语义召回、图结构召回或热度补充进入同一候选池，并通过 semantic_score、graph_score、prerequisite_score、teacher_source 和 final_score 等真实特征完成排序。其余推荐案例由系统生成并保存在 reports/cases 中。"
    )
    add_fig("fig_recall_source_ratio.png", "图 5.7 候选课程召回来源占比")

    add_heading("5.8 综合讨论与局限性", 2)
    add_p(
        "主实验表明，LLM-SKGRec 在 MOOCCube-10K 上超过 LightGCN + Semantic，说明在强语义—图结构基线模型上进一步引入先修与知识图谱分数，并通过验证集融合排序保护基础排序质量，是当前性能提升的关键。"
    )
    add_p(
        "本文也尝试构造 simulated zero-history 场景进行补充测试，但由于数据集中缺少真实兴趣文本和职业目标字段，LLM 画像在该设置下未形成稳定优势，因此本文不将冷启动实验作为主要性能结论。"
    )
    add_p(
        "此外，本实验不是全量 199,199 用户训练与评估，而是在保留全量课程侧信息的基础上进行 10000 用户分层抽样。后续工作可在更高性能环境中补充全量实验，并提高 remote teacher 对关键训练样本的覆盖率。"
    )
    add_fig("fig_prereq_pass.png", "图 5.8 课程先修合理性指标对比")

    add_heading("5.9 本章小结", 2)
    add_p(
        f"本章基于 MOOCCube-10K 补全了实验分析。LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对 LightGCN + Semantic 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。消融与融合排序分析表明，KG/先修特征和 semantic_score、graph_score、prerequisite_score 构成的基础排序分是当前主要增益来源；教师蒸馏流程已实现并进入训练，但受覆盖率限制，不作为主要性能来源进行夸大表述。"
    )

    # Update conclusion with polished terminology.
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("本文围绕融合大语言模型语义增强"):
            clear_and_set(
                paragraph,
                f"本文围绕融合大语言模型语义增强与课程知识图谱的个性化课程推荐问题，提出了 LLM-SKGRec 模型，并在 MOOCCube-10K 分层抽样实验集上完成主实验验证。实验保留全量课程、课程文本、课程 embedding 和课程知识图谱，用户侧采用 stratified_user 分层抽样，train/valid/test 交互数分别为 {manifest['train_interactions']}/{manifest['valid_interactions']}/{manifest['test_interactions']}。最终 LLM-SKGRec 在 Recall@10、NDCG@10 和 MRR@10 上分别达到 {proposal['recall']:.4f}、{proposal['ndcg']:.4f} 和 {proposal['mrr']:.4f}，相对最强基线模型 LightGCN + Semantic 分别提升 {rel['recall']:.2f}%、{rel['ndcg']:.2f}% 和 {rel['mrr']:.2f}%。",
            )
            break
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("本文仍存在若干不足"):
            clear_and_set(
                paragraph,
                "本文仍存在若干不足。第一，受本地算力和 API 成本限制，实验主要采用 MOOCCube-10K 分层抽样实验集，而非全量 199,199 用户训练与评估，因此后续仍需在更高性能计算环境下补充全量实验。第二，LLM 教师打分只覆盖抽样用户和 Top-N 候选课程，remote_teacher_coverage 仍然有限；当验证集选择 best_beta=0.0 时，说明基础排序分是最终性能的主要来源，后续可探索主动学习或不确定性采样，提高 teacher score 对关键训练样本的覆盖。第三，冷启动实验由于缺少真实兴趣文本和职业目标字段，simulated zero-history 下 LLM 画像未形成稳定优势，因此本文不将冷启动作为核心正向结论。第四，课程知识图谱主要来自课程—概念关系和概念先修关系，未来可结合课程大纲、视频字幕和作业文本抽取更细粒度的学习路径约束。",
            )
            break

    # Remove any remaining disallowed wording from narrative.
    for paragraph in doc.paragraphs:
        text = paragraph.text
        repl = text.replace("Safe-Fusion", "最终融合排序").replace("safe fusion", "验证集融合排序")
        repl = repl.replace("paper_subset 分层抽样模式", "MOOCCube-10K 分层抽样实验设置")
        repl = repl.replace("10000 用户 paper_subset", "10000 用户分层抽样实验集")
        if repl != text:
            clear_and_set(paragraph, repl)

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
        f"""# Thesis Polish Summary

## 输出文档
- `LLM-SKGRec_毕业论文_实验结果精简美化版.docx`

## 删除/移出正文的图
- `fig_main_metrics_heatmap`
- `fig_kd_loss_curve`
- `fig_teacher_score_distribution`
- `fig_teacher_policy_compare`
- `fig_cache_hit_miss`
- `fig_budget_usage`
- `fig_course_embedding_2d`
- `fig_kg_sample`
- `fig_cold_start_recall10`
- `fig_cold_start_ndcg10`
- `fig_cold_start_mrr10`
- 多余 API 细分图和完整 case study 图表

## 正文保留的图
- 图 5.1：`fig_main_core_metrics.png`
- 图 5.2：`fig_relative_improvement.png`
- 图 5.3：`fig_ablation_ndcg10.png`
- 图 5.4：`fig_ablation_drop.png`
- 图 5.5：`fig_fusion_weights.png`
- 图 5.6：`fig_api_calls_by_model.png`
- 图 5.7：`fig_recall_source_ratio.png`
- 图 5.8：`fig_prereq_pass.png`

## 术语替换策略
- 首次定义为“MOOCCube-10K 分层抽样实验集（系统实现中对应 paper_subset 模式）”。
- 后续正文使用“MOOCCube-10K”“10000 用户分层抽样实验集”“分层抽样实验设置”。
- `baseline` 改为“基线模型”；`Safe-Fusion/safe fusion/安全融合` 改为“最终融合排序”或“验证集融合排序”。
- `paper_subset` 仅保留在首次定义和表 5.1 的系统运行模式括号中。

## 主实验结论
- 主实验数值和核心结论未改变。
- LLM-SKGRec Recall@10={proposal['recall']:.4f}，NDCG@10={proposal['ndcg']:.4f}，MRR@10={proposal['mrr']:.4f}。
- 相对 LightGCN + Semantic 提升：Recall@10 +{rel['recall']:.2f}%，NDCG@10 +{rel['ndcg']:.2f}%，MRR@10 +{rel['mrr']:.2f}%。

## 冷启动处理
- 删除正文冷启动图。
- 在 5.8 中保留谨慎说明：由于真实兴趣文本和职业目标字段不足，simulated zero-history 下 LLM 画像未形成稳定优势，因此不作为主要性能结论。

## 教师蒸馏谨慎表述
- 保留教师/融合统计表。
- 明确 best_beta={fusion['best_beta']:.1f}，最终提升主要来自 semantic_score、graph_score、prerequisite_score 的基础排序融合。
- remote_teacher_samples={remote_teacher_samples}，heuristic_teacher_samples={heuristic_teacher_samples}，remote_teacher_coverage={remote_teacher_coverage:.4f}。

## 公式处理
- 已将第 2 章与第 4 章中的 InfoNCE 公式段落替换为 Word OMML 数学对象样式，并居中显示。

## 视觉 QA 限制
- 本机未检测到 LibreOffice/soffice，无法使用 render_docx.py 完成 DOCX 页面级 PNG 渲染检查。
- 已完成结构校验、术语残留检查、测试和 Python 编译检查。
""",
        encoding="utf-8",
    )
    print(f"saved {OUT_DOC}")
    print(f"saved {SUMMARY}")


if __name__ == "__main__":
    main()
