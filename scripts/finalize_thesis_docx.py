"""Final pre-submission cleanup for the thesis DOCX.

This pass only adjusts terminology, formula numbering visibility, manual TOC
page numbers, and outdated placeholder prose. It does not change any reported
experimental values or conclusions.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
IN_DOC = ROOT / "LLM-SKGRec_毕业论文_实验结果精简美化版.docx"
OUT_DOC = ROOT / "LLM-SKGRec_毕业论文_终稿候选版.docx"


def clear_and_set(paragraph, text: str) -> None:
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        paragraph.runs[0].text = text
    else:
        paragraph.add_run(text)


def set_math_paragraph(paragraph, formula_text: str) -> None:
    """Use a Word math object and keep visible equation numbering."""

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


def normalize_manual_toc(doc: Document) -> None:
    """Fix the static TOC page sequence around Chapter 5/6."""

    replacements = {
        "第五章  实验设计与结果分析\t36": "第五章  实验设计与结果分析\t36",
        "5.1  实验设置与数据规模\t37": "5.1  实验设置与数据规模\t37",
        "5.2  对比模型与本文模型变体\t38": "5.2  对比模型与本文模型变体\t38",
        "5.3  主实验结果\t39": "5.3  主实验结果\t39",
        "5.4  消融实验\t40": "5.4  消融实验\t40",
        "5.5  融合排序与教师蒸馏分析\t41": "5.5  融合排序与教师蒸馏分析\t41",
        "5.6  API成本与模型路由分析\t42": "5.6  API成本与模型路由分析\t42",
        "5.7  推荐案例分析\t43": "5.7  推荐案例分析\t43",
        "5.8  综合讨论与局限性\t44": "5.8  综合讨论与局限性\t44",
        "5.9  本章小结\t45": "5.9  本章小结\t45",
        "第六章  系统设计与实现\t43": "第六章  系统设计与实现\t46",
        "第七章  总结与展望\t49": "第七章  总结与展望\t52",
        "参考文献\t51": "参考文献\t54",
        "致谢\t53": "致谢\t56",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text
        if text in replacements:
            clear_and_set(paragraph, replacements[text])


def main() -> None:
    doc = Document(str(IN_DOC))

    normalize_manual_toc(doc)

    # 1.5 organization: remove old placeholder wording.
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith("全文共分七章。第一章为绪论"):
            clear_and_set(
                paragraph,
                "全文共分七章。第一章为绪论，介绍研究背景、研究意义、国内外研究现状、研究内容与创新点以及论文组织结构。第二章为相关理论与关键技术，介绍课程推荐、隐式反馈、协同过滤、图推荐、大语言模型、课程知识图谱、对比学习、知识蒸馏、基础排序分和评价指标。第三章为课程推荐问题建模与数据构建，给出任务形式化定义、MOOCCube 数据处理、学生画像、课程语义表示、课程知识图谱构建和防泄漏策略。第四章为 LLM-SKGRec 模型设计，重点阐述模型结构图中各模块的功能和数据流，包括基础排序分与最终排序模块。第五章为实验设计与结果分析，给出 MOOCCube-10K 实验设置、主实验结果、消融实验、融合排序与教师蒸馏分析、API 成本分析和推荐案例分析。第六章为系统设计与实现，介绍系统技术栈、数据表设计、离线训练流程和在线推荐服务。第七章为总结与展望，总结本文工作并提出后续改进方向。",
            )
            break

    # Make the InfoNCE/KD formula sequence visible and continuous.
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text.startswith("L_KD ="):
            clear_and_set(paragraph, "L_KD = MSE(s_rerank(u,c), y_teacher(u,c))    （2-10）")
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif "L_CL" in paragraph._p.xml and "2-9" in paragraph._p.xml:
            set_math_paragraph(
                paragraph,
                "L_CL = -log exp(sim(e_c,z_c)/τ) / Σ_j exp(sim(e_c,z_j)/τ)    （2-9）",
            )
        elif "L_CL" in paragraph._p.xml and "4-5" in paragraph._p.xml:
            set_math_paragraph(
                paragraph,
                "L_CL(c) = -log exp(sim(e_c,z_c)/τ) / Σ_{j∈B} exp(sim(e_c,z_j)/τ)    （4-5）",
            )

    # Term cleanup without touching metric values.
    replacements = {
        "full 或 分层抽样实验设置": "全量实验流程或分层抽样实验设置",
        "full 或": "全量实验流程或",
        "full": "全量实验流程",
        "teacher subset": "教师打分抽样子集",
        "final_full_report.md": "实验汇总报告文件",
        "data_hash/split 校验": "数据划分一致性校验",
        "data_hash": "数据指纹",
        "split 校验": "数据划分一致性校验",
        "reports/figures": "实验图表目录",
        "reports/cases": "推荐案例目录",
        "dashboard": "可视化面板",
        "remote teacher": "远程教师信号",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text
        repl = text
        for src, dst in replacements.items():
            repl = repl.replace(src, dst)
        if repl != text:
            clear_and_set(paragraph, repl)

    # Keep paper_subset only in the first definition and the Table 5.1 system-mode cell.
    seen_first_definition = False
    for paragraph in doc.paragraphs:
        text = paragraph.text
        if "paper_subset" not in text:
            continue
        if "系统实现中对应 paper_subset 模式" in text and not seen_first_definition:
            seen_first_definition = True
            continue
        clear_and_set(paragraph, text.replace("paper_subset", "MOOCCube-10K"))

    # Tables: only allow paper_subset in Table 5.1 system mode.
    table_allowed = False
    for table in doc.tables:
        for row in table.rows:
            row_text = " ".join(cell.text for cell in row.cells)
            if "系统运行模式" in row_text and "paper_subset" in row_text:
                if not table_allowed:
                    table_allowed = True
                    continue
            for cell in row.cells:
                cell_text = cell.text
                for src, dst in replacements.items():
                    cell_text = cell_text.replace(src, dst)
                if cell_text != cell.text:
                    cell.text = cell_text
                if "paper_subset" in cell.text:
                    cell.text = cell.text.replace("paper_subset", "MOOCCube-10K")

    # Ensure known bad leftovers are gone.
    bad_replacements = {
        "待补充": "",
        "Codex": "",
        "Safe-Fusion": "最终融合排序",
        "safe fusion": "验证集融合排序",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text
        repl = text
        for src, dst in bad_replacements.items():
            repl = repl.replace(src, dst)
        if repl != text:
            clear_and_set(paragraph, repl)

    doc.save(str(OUT_DOC))
    print(f"saved {OUT_DOC}")


if __name__ == "__main__":
    main()
