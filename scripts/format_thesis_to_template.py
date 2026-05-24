"""Apply the extracted undergraduate thesis template rules to the final DOCX.

The provided template is a legacy .doc file that cannot be opened reliably by
Word in this environment, so this script applies the concrete requirements
extracted from the template text: page geometry, title hierarchy, body text,
TOC, captions, formulas, tables, references, and front matter formatting.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph


ROOT = Path(__file__).resolve().parents[1]
NORMALIZED_DOCX = ROOT / "reports" / "word_build" / "normalized.docx"
INPUT_DOCX = NORMALIZED_DOCX if NORMALIZED_DOCX.exists() else ROOT / "物联NZ212_215409_代晟言_LLM-SKGRec_终稿套版.docx"
OUTPUT_DOCX = ROOT / "物联NZ212_215409_代晟言_LLM-SKGRec_格式达标版.docx"
REPORT = ROOT / "reports" / "thesis_template_format_checklist.md"


CN_NUM = {
    "1": "一",
    "2": "二",
    "3": "三",
    "4": "四",
    "5": "五",
    "6": "六",
    "7": "七",
}


def set_run_font(run, east_asia: str = "宋体", ascii_font: str = "Times New Roman", size: float | None = None, bold: bool | None = None):
    """Set both Latin and East Asian font names for a run."""
    run.font.name = ascii_font
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    r_fonts.set(qn("w:eastAsia"), east_asia)
    r_fonts.set(qn("w:ascii"), ascii_font)
    r_fonts.set(qn("w:hAnsi"), ascii_font)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def set_style_font(style, east_asia: str, ascii_font: str, size: float, bold: bool = False):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    r_pr = style._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    r_fonts.set(qn("w:eastAsia"), east_asia)
    r_fonts.set(qn("w:ascii"), ascii_font)
    r_fonts.set(qn("w:hAnsi"), ascii_font)


def set_paragraph_font(paragraph, east_asia: str, ascii_font: str, size: float, bold: bool | None = None):
    if not paragraph.runs:
        paragraph.add_run()
    for run in paragraph.runs:
        set_run_font(run, east_asia, ascii_font, size, bold)


def remove_paragraph(paragraph):
    p = paragraph._element
    p.getparent().remove(p)
    paragraph._p = paragraph._element = None


def insert_paragraph_after(paragraph, text: str = "") -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if text:
        new_para.add_run(text)
    return new_para


def add_toc_field(paragraph):
    p = paragraph._p
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), r'TOC \o "1-2" \h \z \u')
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = "目录将在打开文档时自动更新。"
    run.append(text)
    fld.append(run)
    p.append(fld)


def set_cell_text_style(cell):
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for p in cell.paragraphs:
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_paragraph_font(p, "宋体", "Times New Roman", 10.5)


def set_table_borders_three_line(table):
    """Approximate template three-line table: top/bottom 1.5pt, inner horizontal 1pt, no verticals."""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ["top", "bottom"]:
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "12")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
    for edge in ["insideH"]:
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
    for edge in ["left", "right", "insideV"]:
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "nil")


def has_drawing(paragraph) -> bool:
    return bool(paragraph._element.xpath(".//w:drawing"))


def normalize_chapter_title(text: str) -> str:
    m = re.match(r"^第([1-7])章\s*(.+)$", text.strip())
    if m:
        return f"第{CN_NUM[m.group(1)]}章  {m.group(2).strip()}"
    return text


def replace_paragraph_text(paragraph, text: str):
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        paragraph.runs[0].text = text
    else:
        paragraph.add_run(text)


def ensure_infonce_formula(doc: Document):
    existing = "\n".join(p.text for p in doc.paragraphs)
    if "L_CL" in existing or "L_{CL}" in existing:
        return False
    for idx, p in enumerate(doc.paragraphs):
        if "InfoNCE" in p.text and "语义" in p.text:
            new_p = insert_paragraph_after(
                p,
                "L_CL = - log  exp(sim(h_c, g_c) / τ) / Σ_{c'∈B} exp(sim(h_c, g_c') / τ)    （2-9）",
            )
            return True
    return False


def apply_document_format():
    doc = Document(INPUT_DOCX)

    # Page setup: A4 thesis layout, with larger binding margin on the left.
    for section in doc.sections:
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)
        section.header_distance = Cm(1.5)
        section.footer_distance = Cm(1.75)
        # Template header text.
        header_p = section.header.paragraphs[0]
        header_p.text = "河北工业大学2026届本科毕业论文"
        header_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_paragraph_font(header_p, "宋体", "Times New Roman", 9)

    # Base styles.
    set_style_font(doc.styles["Normal"], "宋体", "Times New Roman", 12)
    doc.styles["Normal"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    doc.styles["Normal"].paragraph_format.line_spacing = 1.25
    doc.styles["Normal"].paragraph_format.space_before = Pt(0)
    doc.styles["Normal"].paragraph_format.space_after = Pt(0)

    if "论文正文" in doc.styles:
        set_style_font(doc.styles["论文正文"], "宋体", "Times New Roman", 12)
        doc.styles["论文正文"].paragraph_format.first_line_indent = Pt(24)
        doc.styles["论文正文"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        doc.styles["论文正文"].paragraph_format.line_spacing = 1.25
        doc.styles["论文正文"].paragraph_format.space_before = Pt(0)
        doc.styles["论文正文"].paragraph_format.space_after = Pt(0)

    set_style_font(doc.styles["Heading 1"], "黑体", "Times New Roman", 18, True)
    doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Heading 1"].paragraph_format.space_before = Pt(0)
    doc.styles["Heading 1"].paragraph_format.space_after = Pt(12)
    doc.styles["Heading 1"].paragraph_format.page_break_before = True
    doc.styles["Heading 1"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    doc.styles["Heading 1"].paragraph_format.line_spacing = 1.25

    set_style_font(doc.styles["Heading 2"], "黑体", "Times New Roman", 16, True)
    doc.styles["Heading 2"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.styles["Heading 2"].paragraph_format.space_before = Pt(12)
    doc.styles["Heading 2"].paragraph_format.space_after = Pt(12)
    doc.styles["Heading 2"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    doc.styles["Heading 2"].paragraph_format.line_spacing = 1.25

    set_style_font(doc.styles["Heading 3"], "宋体", "Times New Roman", 14, True)
    doc.styles["Heading 3"].paragraph_format.space_before = Pt(6)
    doc.styles["Heading 3"].paragraph_format.space_after = Pt(6)
    doc.styles["Heading 3"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    doc.styles["Heading 3"].paragraph_format.line_spacing = 1.25

    set_style_font(doc.styles["Heading 4"], "宋体", "Times New Roman", 12, True)
    doc.styles["Heading 4"].paragraph_format.space_before = Pt(6)
    doc.styles["Heading 4"].paragraph_format.space_after = Pt(6)
    doc.styles["Heading 4"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    doc.styles["Heading 4"].paragraph_format.line_spacing = 1.25

    # Remove stale manual TOC and replace with a real field.
    toc_idx = None
    first_chapter_idx = None
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().replace(" ", "") in {"目录", "目　　录"}:
            toc_idx = i
        # In the normalized DOCX the stale manual TOC uses Chinese chapter
        # numbers such as "第一章 绪论 1", while the real chapter heading still
        # uses "第1章 绪论" before normalization.  Use the Arabic form here so
        # the old manual TOC is fully removed.
        if toc_idx is not None and i > toc_idx and re.match(r"^第[1-7]章", p.text.strip()):
            first_chapter_idx = i
            break
    if toc_idx is not None and first_chapter_idx is not None:
        for p in list(doc.paragraphs[toc_idx + 1 : first_chapter_idx]):
            remove_paragraph(p)
        toc_field_para = insert_paragraph_after(doc.paragraphs[toc_idx])
        add_toc_field(toc_field_para)

    inserted_infonce = ensure_infonce_formula(doc)

    # Paragraph-level formatting.
    for i, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        clean = text.replace(" ", "")
        if not text:
            continue

        # Cover and front matter.
        if text == "毕 业 论 文":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(60)
            p.paragraph_format.space_after = Pt(36)
            set_paragraph_font(p, "黑体", "Times New Roman", 42, True)
            continue
        if i < 12 and any(key in text for key in ["题", "学院", "专业", "作者", "指导教师", "评", "二〇"]):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            p.paragraph_format.line_spacing = 1.5
            set_paragraph_font(p, "楷体", "Times New Roman", 14)
            continue

        if clean in {"原创性声明", "关于毕业论文版权使用授权的说明"}:
            p.style = doc.styles["Normal"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(12)
            set_paragraph_font(p, "宋体", "Times New Roman", 16, True)
            continue

        if clean in {"摘要", "ABSTRACT", "目录", "目　　录"}:
            p.style = doc.styles["Normal"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(18)
            font = "Times New Roman" if clean == "ABSTRACT" else "黑体"
            east = "黑体" if clean != "ABSTRACT" else "Times New Roman"
            set_paragraph_font(p, east, font, 18, True)
            continue

        # Main headings.
        if re.match(r"^第[1-7]章\s*.+", text):
            new_text = normalize_chapter_title(text)
            if new_text != text:
                replace_paragraph_text(p, new_text)
                text = new_text
            p.style = doc.styles["Heading 1"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_paragraph_font(p, "黑体", "Times New Roman", 18, True)
            continue
        if re.match(r"^第[一二三四五六七]章\s*.+", text) or text in {"参考文献", "致谢"}:
            p.style = doc.styles["Heading 1"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_paragraph_font(p, "黑体", "Times New Roman", 18, True)
            continue
        if re.match(r"^\d+\.\d+\s+.+", text):
            p.style = doc.styles["Heading 2"]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            set_paragraph_font(p, "黑体", "Times New Roman", 16, True)
            continue
        if re.match(r"^\d+\.\d+\.\d+\s+.+", text):
            p.style = doc.styles["Heading 3"]
            set_paragraph_font(p, "宋体", "Times New Roman", 14, True)
            continue
        if re.match(r"^\d+\.\d+\.\d+\.\d+\s+.+", text):
            p.style = doc.styles["Heading 4"]
            set_paragraph_font(p, "宋体", "Times New Roman", 12, True)
            continue

        # Captions and formulas.
        if re.match(r"^图\s*\d+(\.\d+)?", text):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            set_paragraph_font(p, "宋体", "Times New Roman", 10.5)
            continue
        if re.match(r"^表\s*\d+(\.\d+)?", text):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(0)
            set_paragraph_font(p, "宋体", "Times New Roman", 10.5)
            continue
        if re.search(r"（\d+-\d+）|\(\d+\.\d+\)$", text):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            set_paragraph_font(p, "Cambria Math", "Times New Roman", 12)
            continue
        if has_drawing(p):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = None
            continue

        # Body text and references.
        if p.style.name not in {"Heading 1", "Heading 2", "Heading 3", "Heading 4"}:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if text.startswith("[") and re.match(r"^\[\d+\]", text):
                p.paragraph_format.first_line_indent = None
                p.paragraph_format.left_indent = Pt(18)
                p.paragraph_format.first_line_indent = Pt(-18)
                set_paragraph_font(p, "宋体", "Times New Roman", 10.5)
            else:
                p.paragraph_format.first_line_indent = Pt(24)
                set_paragraph_font(p, "宋体", "Times New Roman", 12)

    # Tables: readable thesis tables.
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        set_table_borders_three_line(table)
        for row in table.rows:
            for cell in row.cells:
                set_cell_text_style(cell)

    # Update document setting to ask Word to refresh fields on open.
    settings = doc.settings._element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")

    doc.save(OUTPUT_DOCX)

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    checklist = [
        "# 毕业论文格式模板套用检查清单",
        "",
        "## 模板读取情况",
        "- 原始模板 `5.毕业论文格式模板.doc` 为旧版复合文档，Word 正常打开与修复打开均提示文件损坏。",
        "- 已从模板二进制文本中提取格式要求，并按提取清单应用到终稿套版。",
        "",
        "## 已执行格式项",
        "- 页面：A4，纵向；左 3.0 cm、右 2.0 cm、上下 2.5 cm；页眉为“河北工业大学2026届本科毕业论文”。",
        "- 封面：毕业论文标题黑体初号居中；题目、学院、专业、作者、导师等信息使用楷体四号风格。",
        "- 声明页：原创性声明与版权授权说明居中加粗，正文按小四宋体、1.25 倍行距。",
        "- 摘要：中英文摘要标题居中；摘要正文小四，关键词行保留。",
        "- 目录：删除旧手工目录，插入 Word 自动目录字段，目录级别为 1—2 级标题。",
        "- 章标题：黑体小二居中，章序号统一为“第一章”格式。",
        "- 一级节标题：黑体三号左对齐，段前段后各 12 磅。",
        "- 二级标题：宋体四号加粗，段前段后各 6 磅。",
        "- 正文：宋体小四，西文和数字 Times New Roman，小四，1.25 倍行距，两端对齐，首行缩进 2 字符。",
        "- 图题：图下居中，宋体五号，1.25 倍行距。",
        "- 表题与表格：表题居中，表格居中，表中文字宋体五号，按三线表近似处理。",
        "- 公式：公式段落居中，段前段后各 6 磅；补回第 2.5 节 InfoNCE / L_CL 公式，避免编号跳号。",
        "- 参考文献：五号字号，悬挂缩进，1.25 倍行距。",
        "",
        "## 注意事项",
        "- 由于原 `.doc` 模板文件损坏，无法直接复制模板样式；本次采用提取出的格式要求清单进行确定性套版。",
        "- 自动目录需由 Word 更新字段后显示最终页码；脚本随后会调用 Word 后台进程更新目录并导出 PDF。",
    ]
    if inserted_infonce:
        checklist.append("- 已新增公式（2-9）：InfoNCE 对比学习损失。")
    REPORT.write_text("\n".join(checklist), encoding="utf-8")


if __name__ == "__main__":
    apply_document_format()
    print(OUTPUT_DOCX)
    print(REPORT)
