"""Inspect DOCX paragraph structure for thesis templating."""

from __future__ import annotations

from pathlib import Path

from docx import Document


def dump(path: Path, limit: int = 140) -> None:
    doc = Document(str(path.resolve()))
    print(f"FILE: {path.name}")
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)}")
    for i, paragraph in enumerate(doc.paragraphs[:limit]):
        text = paragraph.text.strip()
        if text:
            print(f"{i:03d} | {paragraph.style.name} | {text[:140]}")


def main() -> None:
    files = [p for p in Path(".").glob("*.docx") if not p.name.startswith("~$")]
    for path in files:
        print(path.name, path.stat().st_size)
    template = next(path for path in files if "NZ212" in path.name)
    final = next(path for path in files if "终稿候选版" in path.name)
    print("\n--- TEMPLATE ---")
    dump(template)
    print("\n--- FINAL ---")
    dump(final)


if __name__ == "__main__":
    main()
