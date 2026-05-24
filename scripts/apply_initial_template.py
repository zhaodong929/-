"""Apply the initial draft DOCX layout to the final thesis content.

The output keeps the first front-matter pages of the initial draft as the
format template, reuses its TOC paragraph styles, and inserts the final thesis
content from the abstract onward. Chapter 5 figures are reinserted from the
project figure directory so media relationships remain valid.
"""

from __future__ import annotations

import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "物联NZ212_215409_代晟言初稿基于LLM的课程推荐算法研究_初稿.docx"
FINAL = ROOT / "LLM-SKGRec_毕业论文_终稿候选版.docx"
OUTPUT = ROOT / "物联NZ212_215409_代晟言_LLM-SKGRec_终稿套版.docx"
FIG_DIR = ROOT / "reports" / "figures"


FIGURE_BY_CAPTION = {
    "图 5.1": "fig_main_core_metrics.png",
    "图 5.2": "fig_relative_improvement.png",
    "图 5.3": "fig_ablation_ndcg10.png",
    "图 5.4": "fig_ablation_drop.png",
    "图 5.5": "fig_fusion_weights.png",
    "图 5.6": "fig_api_calls_by_model.png",
    "图 5.7": "fig_recall_source_ratio.png",
    "图 5.8": "fig_prereq_pass.png",
}


def body_elements_between(doc: Document, start_idx: int):
    """Return body XML elements from a paragraph index to the end."""

    start_el = doc.paragraphs[start_idx]._element
    children = list(doc._body._element)
    start = children.index(start_el)
    return children[start:]


def remove_from_paragraph(doc: Document, start_idx: int) -> None:
    """Remove body elements starting from a paragraph index."""

    body = doc._body._element
    start_el = doc.paragraphs[start_idx]._element
    children = list(body)
    start = children.index(start_el)
    for element in children[start:]:
        body.remove(element)


def has_drawing(element) -> bool:
    return bool(element.xpath(".//w:drawing"))


def clear_and_set(paragraph, text: str) -> None:
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        paragraph.runs[0].text = text
    else:
        paragraph.add_run(text)


def normalize_styles(doc: Document) -> None:
    """Map imported final-content paragraphs onto template-friendly styles."""

    in_toc = False
    try:
        abstract_idx = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "摘　　要")
    except StopIteration:
        abstract_idx = 0
    for idx, paragraph in enumerate(doc.paragraphs):
        if idx < abstract_idx:
            continue
        text = paragraph.text.strip()
        if not text:
            continue
        if text == "目　　录":
            in_toc = True
            paragraph.style = "Normal"
            continue
        if in_toc and text.startswith("第1章"):
            in_toc = False
        if in_toc:
            if text.startswith("第") or text.startswith("参考文献") or text.startswith("致谢"):
                paragraph.style = "toc 1"
            elif text[:1].isdigit() and text.count(".") >= 2:
                paragraph.style = "toc 3"
            elif text[:1].isdigit():
                paragraph.style = "toc 2"
            continue
        if text in {"摘　　要", "ABSTRACT", "参考文献", "致谢"}:
            paragraph.style = "Normal"
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            continue
        if text.startswith("第") and ("章" in text) and len(text) < 30:
            paragraph.style = "Normal"
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(15)
            continue
        if text[:1].isdigit() and "." in text and len(text) < 50:
            paragraph.style = "Normal"
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(12)
            continue
        if text.startswith("图 ") or text.startswith("表 "):
            paragraph.style = "Normal"
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.size = Pt(9)
            continue
        # Preserve formula paragraphs as-is; body text uses template's thesis body style.
        if "m:oMath" not in paragraph._p.xml:
            try:
                paragraph.style = "论文正文"
            except KeyError:
                paragraph.style = "Normal"


def insert_figures_before_captions(doc: Document) -> None:
    """Insert Chapter 5 figures before their captions."""

    captions = list(doc.paragraphs)
    for paragraph in captions:
        text = paragraph.text.strip()
        key = next((prefix for prefix in FIGURE_BY_CAPTION if text.startswith(prefix)), None)
        if not key:
            continue
        fig_path = FIG_DIR / FIGURE_BY_CAPTION[key]
        if not fig_path.exists():
            continue
        image_para = doc.add_paragraph()
        image_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        image_para.add_run().add_picture(str(fig_path), width=Inches(5.7))
        paragraph._p.addprevious(image_para._p)


def remove_orphan_image_paragraphs(doc: Document) -> None:
    """Remove copied drawing paragraphs with invalid relationships."""

    body = doc._body._element
    for paragraph in list(doc.paragraphs):
        if "w:drawing" in paragraph._p.xml:
            body.remove(paragraph._p)


def main() -> None:
    template = Document(str(TEMPLATE))
    final = Document(str(FINAL))

    # Keep template front pages and its TOC-format context up to the abstract.
    template_abstract_idx = next(i for i, p in enumerate(template.paragraphs) if p.text.strip() == "摘　　要")
    final_abstract_idx = next(i for i, p in enumerate(final.paragraphs) if p.text.strip() == "摘　　要")

    remove_from_paragraph(template, template_abstract_idx)

    body = template._body._element
    for element in body_elements_between(final, final_abstract_idx):
        if has_drawing(element):
            continue
        body.append(copy.deepcopy(element))

    # Set the title on the preserved cover page while retaining cover layout.
    for paragraph in template.paragraphs[:20]:
        if paragraph.text.strip().startswith("题"):
            clear_and_set(paragraph, "题       目： 融合大语言模型语义增强与课程知识图谱的个性化课程推荐算法研究与实现")
            break

    remove_orphan_image_paragraphs(template)
    insert_figures_before_captions(template)
    normalize_styles(template)

    for paragraph in template.paragraphs:
        text = paragraph.text
        if text.startswith("表 5.2 给出核心排序指标。"):
            clear_and_set(paragraph, text.replace("表 5.2 给出核心排序指标。", "表5.2给出核心排序指标。"))

    # Keep the one allowed paper_subset occurrence in first definition and table.
    seen = False
    for paragraph in template.paragraphs:
        text = paragraph.text
        if "paper_subset" not in text:
            continue
        if "系统实现中对应 paper_subset 模式" in text and not seen:
            seen = True
            continue
        clear_and_set(paragraph, text.replace("paper_subset", "MOOCCube-10K"))

    template.save(str(OUTPUT))
    print(f"saved {OUTPUT}")


if __name__ == "__main__":
    main()
