"""Replace plain-text thesis formulas with Word-native OMML equations.

The formulas are authored as LaTeX strings, converted by Pandoc into Word OMML,
and then transplanted into the target thesis DOCX.  This preserves Word
editability and avoids rasterizing formulas through a PDF detour.
"""

from __future__ import annotations

import copy
import shutil
import subprocess
import zipfile
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "reports" / "formula_build"
BUILD.mkdir(parents=True, exist_ok=True)


FORMULAS: list[tuple[str, str]] = [
    ("2-1", r"R=\{(u,c)\mid u\in U,\ c\in C,\ r_{uc}=1\}"),
    ("2-2", r"\operatorname{TopK}(u)=\operatorname{argsort}_{c\in C\setminus C_u^{\mathrm{train}}}s(u,c)"),
    ("2-3", r"e_i^{(k+1)}=\sum_{j\in\mathcal{N}(i)}\frac{1}{\sqrt{|\mathcal{N}(i)|\,|\mathcal{N}(j)|}}e_j^{(k)}"),
    ("2-4", r"s_{\mathrm{graph}}(u,c)=z_u^{\top}z_c"),
    ("2-5", r"e_c=\operatorname{Encoder}(x_c),\quad e_u=\operatorname{Encoder}(p_u)"),
    ("2-6", r"s_{\mathrm{sem}}(u,c)=\cos(e_u,e_c)=\frac{e_u\cdot e_c}{\|e_u\|\,\|e_c\|}"),
    ("2-7", r"KG=(V,E,R),\quad V=U\cup C\cup K\cup A"),
    ("2-8", r"s_{\mathrm{prereq}}(u,c)=\frac{|K_u^{\mathrm{hist}}\cap \operatorname{Pre}(K_c)|}{|\operatorname{Pre}(K_c)|}"),
    ("2-9", r"L_{\mathrm{CL}}=-\log\frac{\exp(\operatorname{sim}(h_c,g_c)/\tau)}{\sum_{c'\in B}\exp(\operatorname{sim}(h_c,g_{c'})/\tau)}"),
    ("2-10", r"L_{\mathrm{KD}}=\operatorname{MSE}(s_{\mathrm{rerank}}(u,c),y_{\mathrm{teacher}}(u,c))"),
    ("2-11", r"\operatorname{base\_score}(u,c)=w_s\,s_{\mathrm{sem}}(u,c)+w_g\,s_{\mathrm{graph}}(u,c)+w_p\,s_{\mathrm{prereq}}(u,c)"),
    ("2-12", r"\operatorname{final\_score}(u,c)=\beta\,s_{\mathrm{rerank}}(u,c)+(1-\beta)\operatorname{base\_score}(u,c)"),
    ("3-1", r"f:(R,X,P,KG)\rightarrow\{\operatorname{TopK}(u)\mid u\in U\}"),
    ("4-6", r"s_{\mathrm{rerank}}(u,c)=\operatorname{MLP}([s_{\mathrm{sem}},s_{\mathrm{graph}},s_{\mathrm{prereq}},pop,overlap,diff,category])"),
    ("4-8", r"\operatorname{base\_score}(u,c)=w_s\,\operatorname{semantic\_score}(u,c)+w_g\,\operatorname{graph\_score}(u,c)+w_p\,\operatorname{prerequisite\_score}(u,c)"),
    ("4-9", r"\operatorname{final\_score}(u,c)=\beta\,s_{\mathrm{rerank}}(u,c)+(1-\beta)\operatorname{base\_score}(u,c)"),
]


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}


def qn(tag: str) -> str:
    prefix, local = tag.split(":")
    return f"{{{NS[prefix]}}}{local}"


def build_formula_docx() -> Path:
    """Render LaTeX math to a temporary DOCX through Pandoc."""
    md_path = BUILD / "formulas.md"
    docx_path = BUILD / "formulas.docx"
    lines = []
    for num, latex in FORMULAS:
        # Include equation number inside the math object.  Pandoc's OMML writer
        # drops LaTeX \\tag, so the number is represented explicitly.
        lines.append(f"$${latex}\\qquad\\text{{({num})}}$$")
        lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    subprocess.run(["pandoc", str(md_path), "-o", str(docx_path)], check=True, cwd=ROOT)
    return docx_path


def extract_omml_by_number(formula_docx: Path) -> dict[str, etree._Element]:
    with zipfile.ZipFile(formula_docx) as zf:
        xml = zf.read("word/document.xml")
    root = etree.fromstring(xml)
    omml_nodes = root.xpath("//m:oMathPara", namespaces=NS)
    if len(omml_nodes) != len(FORMULAS):
        raise RuntimeError(f"Expected {len(FORMULAS)} OMML formulas, found {len(omml_nodes)}")
    return {num: copy.deepcopy(node) for (num, _), node in zip(FORMULAS, omml_nodes)}


def paragraph_text(p: etree._Element) -> str:
    return "".join(p.xpath(".//w:t/text()", namespaces=NS))


def clear_keep_ppr(p: etree._Element) -> etree._Element:
    ppr = p.find(qn("w:pPr"))
    for child in list(p):
        if child is not ppr:
            p.remove(child)
    if ppr is None:
        ppr = etree.Element(qn("w:pPr"))
        p.insert(0, ppr)
    return ppr


def set_formula_ppr(ppr: etree._Element):
    # Center formula line; 6 pt before/after.
    for tag in ["w:jc", "w:spacing"]:
        old = ppr.find(qn(tag))
        if old is not None:
            ppr.remove(old)
    jc = etree.Element(qn("w:jc"))
    jc.set(qn("w:val"), "center")
    spacing = etree.Element(qn("w:spacing"))
    spacing.set(qn("w:before"), "120")
    spacing.set(qn("w:after"), "120")
    ppr.append(jc)
    ppr.append(spacing)


def target_docx() -> Path:
    candidates = [
        p for p in ROOT.glob("*.docx")
        if "NZ212" in p.name and "SKGRec" in p.name and ("格式" in p.name or p.stat().st_size > 900000)
    ]
    if not candidates:
        raise FileNotFoundError("Cannot locate formatted thesis DOCX")
    # Prefer the current formatted output.
    candidates.sort(key=lambda p: ("格式" in p.name, p.stat().st_mtime), reverse=True)
    return candidates[0]


def replace_formulas():
    formula_docx = build_formula_docx()
    omml = extract_omml_by_number(formula_docx)

    target = target_docx()
    out = ROOT / "物联NZ212_215409_代晟言_LLM-SKGRec_公式修正版.docx"
    work = BUILD / "target.docx"
    shutil.copy2(target, work)

    with zipfile.ZipFile(work) as zin:
        xml = zin.read("word/document.xml")
        entries = {name: zin.read(name) for name in zin.namelist() if name != "word/document.xml"}

    root = etree.fromstring(xml)
    replaced: list[str] = []
    for p in root.xpath("//w:body/w:p", namespaces=NS):
        text = paragraph_text(p)
        for num, _ in FORMULAS:
            if f"（{num}）" in text or f"({num})" in text:
                ppr = clear_keep_ppr(p)
                set_formula_ppr(ppr)
                p.append(copy.deepcopy(omml[num]))
                replaced.append(num)
                break

    missing = [num for num, _ in FORMULAS if num not in replaced]
    if missing:
        raise RuntimeError(f"Missing formulas not replaced: {missing}")

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", new_xml)

    report = ROOT / "reports" / "formula_repair_summary.md"
    report.write_text(
        "\n".join(
            [
                "# 公式修复说明",
                "",
                "- 已将正文中的纯文本公式替换为由 LaTeX 数学表达式经 Pandoc 转换得到的 Word 原生 OMML 公式对象。",
                "- 未采用 PDF 公式截图方式，原因是 PDF 转 Word 容易将公式栅格化，影响后续修改与排版。",
                f"- 替换公式数量：{len(replaced)}。",
                "- 替换编号：" + "、".join(replaced),
                "- 公式段落按模板要求设置为居中，段前段后 6 磅。",
                "",
                "输出文件：`物联NZ212_215409_代晟言_LLM-SKGRec_公式修正版.docx`",
            ]
        ),
        encoding="utf-8",
    )
    print(out)
    print(report)


if __name__ == "__main__":
    replace_formulas()
