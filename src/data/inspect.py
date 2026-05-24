"""MOOCCube dataset discovery and inspection."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from src.utils.io import ensure_parent


TEXT_SUFFIXES = {".json", ".jsonl", ".csv", ".txt", ".tsv"}
ROLE_HINTS = {
    "courses": ("course.json", "course.csv"),
    "users": ("user.json", "user.csv"),
    "interactions": ("user-course", "rel_user_course"),
    "concepts": ("concept.json", "concept.csv"),
    "course_concepts": ("course-concept", "rel_course_concept"),
    "course_videos": ("course-video", "rel_course_video"),
    "video_concepts": ("video-concept", "rel_video_concept"),
    "teachers": ("teacher",),
    "schools": ("school",),
    "prerequisites": ("prerequisite",),
}


def has_mooccube_shape(path: Path) -> bool:
    """Return true for a directory containing recognizable MOOCCube files."""
    names = {child.name.lower() for child in path.rglob("*") if child.is_file()}
    return any("course" in name for name in names) and any("user" in name for name in names)


def locate_mooccube(search_roots: Iterable[str | Path], root: Path | None = None) -> Path:
    """Find a MOOCCube directory without requiring a fixed release layout."""
    base = root or Path.cwd()
    candidates: list[Path] = []
    for value in search_roots:
        start = Path(value)
        start = start if start.is_absolute() else base / start
        if not start.exists():
            continue
        candidates.append(start)
        candidates.extend(path for path in start.rglob("*") if path.is_dir() and "mooc" in path.name.lower())
    shaped = [path for path in candidates if has_mooccube_shape(path)]
    if not shaped:
        raise FileNotFoundError("Could not locate a MOOCCube-shaped directory.")
    def score(path: Path) -> tuple[int, int, int]:
        names = {child.name.lower() for child in path.iterdir()} if path.exists() else set()
        direct_layout = int(bool({"entities", "relations", "moocqa"} & names))
        mooc_named = int("mooc" in path.name.lower())
        return direct_layout, mooc_named, len(path.parts)

    return max(shaped, key=score)


def safe_sample(path: Path, max_lines: int = 3, max_chars: int = 420) -> list[str]:
    """Read a bounded text sample from common encodings."""
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "latin1"):
        try:
            lines: list[str] = []
            with path.open("r", encoding=encoding, errors="replace") as handle:
                for _ in range(max_lines):
                    line = handle.readline()
                    if not line:
                        break
                    lines.append(line.rstrip()[:max_chars])
            return lines
        except OSError:
            return ["<unreadable>"]
    return ["<encoding unavailable>"]


def infer_roles(files: Iterable[Path]) -> dict[str, list[str]]:
    """Infer semantic dataset roles from file names."""
    detected: dict[str, list[str]] = {}
    for role, hints in ROLE_HINTS.items():
        matches = [str(path) for path in files if any(hint in path.name.lower() for hint in hints)]
        if matches:
            detected[role] = matches[:8]
    return detected


def build_inspection_report(raw_dir: Path, report_path: Path) -> dict[str, list[str]]:
    """Write a markdown file tree, bounded samples, and role inference."""
    files = sorted(path for path in raw_dir.rglob("*") if path.is_file())
    roles = infer_roles(files)
    lines = [
        "# MOOCCube Data Inspection Report",
        "",
        f"- Detected root: `{raw_dir}`",
        f"- File count: `{len(files)}`",
        "",
        "## Inferred Roles",
        "",
    ]
    for role, matches in roles.items():
        lines.append(f"- **{role}**: " + ", ".join(f"`{Path(match).relative_to(raw_dir)}`" for match in matches))
    lines.extend(["", "## File Tree", ""])
    for path in files:
        rel = path.relative_to(raw_dir)
        suffix = path.suffix.lower() or "<none>"
        lines.append(f"- `{rel}` - {path.stat().st_size:,} bytes - `{suffix}`")
    lines.extend(["", "## Bounded Samples", ""])
    for path in files:
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        lines.append(f"### `{path.relative_to(raw_dir)}`")
        lines.append("")
        lines.append("```text")
        lines.extend(safe_sample(path))
        lines.append("```")
        lines.append("")
    lines.extend(
        [
            "## Notes",
            "",
            "- Samples are bounded so large activity and paper files are not loaded during inspection.",
            "- File role inference uses path/name hints only. Preprocessing validates available columns and records fallbacks.",
        ]
    )
    ensure_parent(report_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({role: len(matches) for role, matches in roles.items()}, ensure_ascii=False))
    return roles
