"""Check generated templated DOCX."""

from __future__ import annotations

from pathlib import Path

from docx import Document


def main() -> None:
    path = next(p for p in Path(".").glob("*.docx") if "终稿套版" in p.name)
    doc = Document(str(path.resolve()))
    print("file", path.name)
    print("paras", len(doc.paragraphs), "tables", len(doc.tables))
    for i, paragraph in enumerate(doc.paragraphs[:120]):
        text = paragraph.text.strip()
        if text:
            print(i, paragraph.style.name, text[:120])
    text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    for word in ["待补充", "Codex", "Safe-Fusion", "safe fusion", "paper_subset"]:
        print(
            word,
            text.count(word),
            sum(cell.text.count(word) for table in doc.tables for row in table.rows for cell in row.cells),
        )
    print("fig/table captions")
    for i, paragraph in enumerate(doc.paragraphs):
        text = paragraph.text.strip()
        if text.startswith("图 5.") or text.startswith("表 5."):
            print(i, text)
    print("drawing paragraphs", sum(1 for paragraph in doc.paragraphs if "w:drawing" in paragraph._p.xml))


if __name__ == "__main__":
    main()
