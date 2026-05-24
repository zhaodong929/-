"""Replace only Section 5.7 in the thesis DOCX with a stronger case analysis."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parents[1]


def target_docx() -> Path:
    p = ROOT / "物联NZ212_215409_代晟言_LLM-SKGRec_格式达标版.docx"
    if not p.exists():
        raise FileNotFoundError("未找到格式达标版 DOCX")
    return p


def set_run_font(run, east_asia="宋体", ascii_font="Times New Roman", size=12, bold=None):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    r_fonts.set(qn("w:eastAsia"), east_asia)
    r_fonts.set(qn("w:ascii"), ascii_font)
    r_fonts.set(qn("w:hAnsi"), ascii_font)


def format_para(p, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=True):
    p.alignment = align
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(24) if first_indent else None
    if not p.runs:
        p.add_run()
    for r in p.runs:
        set_run_font(r, "宋体", "Times New Roman", size, bold)


def insert_paragraph_after(p, text="", style=None):
    new_p = OxmlElement("w:p")
    p._p.addnext(new_p)
    paragraph = type(p)(new_p, p._parent)
    if style is not None:
        paragraph.style = style
    if text:
        paragraph.add_run(text)
    return paragraph


def insert_table_after(paragraph, rows):
    doc = paragraph._parent
    table = doc.add_table(rows=len(rows), cols=len(rows[0]), width=Cm(16))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(value)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j != len(row) - 1 else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
                p.paragraph_format.line_spacing = 1.25
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs:
                    set_run_font(r, "宋体", "Times New Roman", 10.5, i == 0)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge, sz in [("top", "12"), ("bottom", "12"), ("insideH", "6")]:
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
    for edge in ["left", "right", "insideV"]:
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "nil")

    paragraph._p.addnext(tbl)
    return table


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width_cm: float):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(width_cm * 567)))
    tc_w.set(qn("w:type"), "dxa")


def set_table_cell_borders(cell, top=None, bottom=None, left="nil", right="nil"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge, spec in {"top": top, "bottom": bottom, "left": left, "right": right}.items():
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        if spec is None:
            el.set(qn("w:val"), "nil")
        elif spec == "nil":
            el.set(qn("w:val"), "nil")
        else:
            val, sz = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")


def insert_three_line_table_after(paragraph, rows, widths):
    table = insert_table_after(paragraph, rows)
    table.style = None
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            set_cell_width(cell, widths[c_idx])
            if r_idx == 0:
                set_cell_shading(cell, "F3F4F6")
            top = ("single", 12) if r_idx == 0 else None
            bottom = ("single", 8) if r_idx == 0 else (("single", 12) if r_idx == len(table.rows) - 1 else None)
            set_table_cell_borders(cell, top=top, bottom=bottom)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx != len(row.cells) - 1 else WD_ALIGN_PARAGRAPH.LEFT
                if r_idx == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    set_run_font(run, "宋体", "Times New Roman", 9.5, r_idx == 0)
    return table


def remove_between(start_p, end_p):
    body = start_p._p.getparent()
    elements = list(body)
    s = elements.index(start_p._p)
    e = elements.index(end_p._p)
    for elem in elements[s + 1 : e]:
        body.remove(elem)


def main():
    path = target_docx()
    backup = path.with_name(path.stem + "_case_backup.docx")
    if not backup.exists():
        backup.write_bytes(path.read_bytes())

    doc = Document(path)
    start = end = None
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("5.7") and p.style.name.startswith("Heading"):
            start = p
        elif t.startswith("5.8") and start is not None and p.style.name.startswith("Heading"):
            end = p
            break
    if start is None or end is None:
        raise RuntimeError("未找到 5.7 到 5.8 的章节边界")

    remove_between(start, end)

    # Insert content in reverse order after the heading.
    cursor = start
    content_items = []

    content_items.append(("p", "本文选取两个由系统生成的代表性推荐案例，用于说明 LLM-SKGRec 并不是由大语言模型直接生成课程列表，而是将语义召回、图结构召回、先修约束和最终排序分统一到可解释的推荐流程中。第一个案例为 warm 用户 U_10017973，历史课程数为 6。该用户候选结果中，Web 前端、数字集成电路和 MEMS 等课程具有较强工程或计算机技术属性，能够体现语义、结构和先修特征的共同作用。"))
    content_items.append(("caption", "表 5.6 学生 U_10017973 的技术类推荐课程特征"))
    content_items.append(("three_line_table", [
        ["课程", "semantic", "graph", "prereq", "final", "推荐证据"],
        ["Web前端攻城狮（2019春）", "0.640", "0.620", "0.273", "0.291", "语义与图结构得分均较高，适合作为软件开发方向候选课程。"],
        ["数字集成电路分析与设计（2019春）", "0.643", "0.498", "1.000", "0.185", "先修概念覆盖充分，体现知识图谱对学习路径合理性的约束。"],
        ["MEMS与微系统（2019春）", "0.634", "0.500", "1.000", "0.079", "具备微电子/工程技术属性，最终排序仍会结合其他特征进行降权。"],
    ]))

    content_items.append(("p", "第二个补充案例是 cold_few 用户 U_10017076，历史课程数为 3。与零历史或单历史用户相比，该用户已经有少量课程行为，模型能够利用语义召回和部分先修/标签信号得到更集中的技术—创新方向候选。"))
    content_items.append(("caption", "表 5.7 学生 U_10017076 的少历史推荐课程特征"))
    content_items.append(("three_line_table", [
        ["课程", "semantic", "graph", "prereq", "final", "推荐证据"],
        ["Web前端攻城狮（2019春）", "0.650", "0.563", "0.091", "0.465", "语义匹配和图结构得分同时较高，适合作为计算机应用方向候选课程。"],
        ["决胜移动互联网：创业者的商业模式课（2019春）", "0.652", "0.528", "0.250", "0.354", "与技术产品和互联网创业方向相关，体现语义召回与少量先修信号的组合。"],
        ["数字集成电路分析与设计（2019春）", "0.619", "0.496", "0.200", "0.231", "属于电子信息与硬件基础课程，语义得分和先修得分均提供一定支撑。"],
    ]))
    content_items.append(("p", "综合来看，两个案例均表明：模型最终推荐并不依赖 LLM 直接决定课程列表，而是记录候选来源、semantic_score、graph_score、prereq_score 和 final_score 等真实证据。与单一语义召回相比，最终排序能够进一步考虑课程结构、先修满足度和基础排序稳定性，从而得到更符合技术学习路径的课程候选。其余完整案例由系统生成并保存在 reports/cases 目录中。"))
    content_items.append(("figure", str(ROOT / "reports" / "figures" / "fig_recall_source_ratio.png")))
    content_items.append(("caption", "图 5.7 候选课程召回来源占比"))

    for kind, payload in content_items:
        if kind == "p":
            cursor = insert_paragraph_after(cursor, payload, style=doc.styles["Body Text"])
            format_para(cursor)
        elif kind == "caption":
            cursor = insert_paragraph_after(cursor, payload, style=doc.styles["Body Text"])
            format_para(cursor, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
        elif kind == "table":
            table = insert_table_after(cursor, payload)
            # Need a paragraph after table as the next insertion cursor.
            cursor = insert_paragraph_after(cursor, "", style=doc.styles["Body Text"])
            format_para(cursor)
        elif kind == "three_line_table":
            table = insert_three_line_table_after(cursor, payload, [4.2, 1.6, 1.4, 1.4, 1.4, 6.0])
            cursor = insert_paragraph_after(cursor, "", style=doc.styles["Body Text"])
            format_para(cursor)
        elif kind == "figure":
            fig_path = Path(payload)
            if fig_path.exists():
                cursor = insert_paragraph_after(cursor, "", style=doc.styles["Body Text"])
                cursor.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cursor.paragraph_format.first_line_indent = None
                cursor.add_run().add_picture(str(fig_path), width=Cm(11.5))

    doc.save(path)
    print(path)
    print(backup)


if __name__ == "__main__":
    main()
