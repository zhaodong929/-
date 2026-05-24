"""Adaptive loader for several MOOCCube release layouts."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from tqdm import tqdm

from src.data.inspect import locate_mooccube


def first_present(record: dict[str, Any], candidates: Iterable[str], default: Any = "") -> Any:
    """Return the first non-empty candidate field."""
    lowered = {str(key).lower(): key for key in record}
    for candidate in candidates:
        key = lowered.get(candidate.lower())
        if key is not None and record.get(key) not in (None, ""):
            return record[key]
    return default


class MOOCCubeLoader:
    """Read entities and relations from JSONL-like, CSV, or TSV MOOCCube files."""

    def __init__(
        self,
        raw_dir: str | Path | None = None,
        search_roots: Iterable[str | Path] = (),
        project_root: str | Path | None = None,
        limit: int | None = None,
    ) -> None:
        root = Path(project_root) if project_root else Path.cwd()
        self.raw_dir = Path(raw_dir) if raw_dir else locate_mooccube(search_roots, root)
        self.limit = limit if limit and limit > 0 else None
        self.files = sorted(path for path in self.raw_dir.rglob("*") if path.is_file())

    def find_file(self, role: str, prefer_json: bool = True) -> Path | None:
        """Choose the best file for a semantic role from release-specific names."""
        role_hints = {
            "courses": ("entities/course.json", "tuples/course.csv", "course.json", "course.csv"),
            "users": ("entities/user.json", "tuples/user.csv", "user.json", "user.csv"),
            "concepts": ("entities/concept.json", "tuples/concept.csv", "concept.json", "concept.csv"),
            "course_concepts": ("relations/course-concept.json", "rel_course_concept.csv", "course-concept"),
            "course_videos": ("relations/course-video.json", "rel_course_video.csv", "course-video"),
            "video_concepts": ("relations/video-concept.json", "rel_video_concept.csv", "video-concept"),
            "user_courses": ("entities/user.json", "relations/user-course.json", "rel_user_course.csv"),
            "teacher_courses": ("rel_teacher_course.csv", "teacher-course.json", "teacher-course"),
            "school_courses": ("rel_school_course.csv", "school-course.json", "school-course"),
            "prerequisites": ("rel_prerequisite_dependency.csv", "prerequisite-dependency.json", "prerequisite"),
        }.get(role, (role,))
        choices = []
        for path in self.files:
            norm = path.as_posix().lower()
            if any(hint.lower() in norm for hint in role_hints):
                choices.append(path)
        if not choices:
            return None
        if prefer_json:
            choices.sort(key=lambda path: (path.suffix.lower() not in {".json", ".jsonl"}, len(path.as_posix())))
        else:
            choices.sort(key=lambda path: (path.suffix.lower() not in {".csv", ".tsv"}, len(path.as_posix())))
        return choices[0]

    @staticmethod
    def _open_text(path: Path):
        for encoding in ("utf-8-sig", "utf-8", "gb18030", "latin1"):
            try:
                handle = path.open("r", encoding=encoding, errors="strict")
                handle.readline()
                handle.seek(0)
                return handle
            except UnicodeError:
                if "handle" in locals():
                    handle.close()
        return path.open("r", encoding="utf-8", errors="replace")

    def read_records(self, path: Path | None) -> list[dict[str, Any]]:
        """Read common tabular and one-JSON-object-per-line formats."""
        if not path:
            return []
        suffix = path.suffix.lower()
        if suffix in {".csv", ".tsv"}:
            with self._open_text(path) as handle:
                sniff = handle.readline()
                handle.seek(0)
                sep = "\t" if suffix == ".tsv" or ("\t" in sniff and "," not in sniff) else ","
                frame = pd.read_csv(handle, sep=sep, dtype=str, keep_default_na=False)
            if self.limit:
                frame = frame.head(self.limit)
            return frame.to_dict("records")
        rows: list[dict[str, Any]] = []
        with self._open_text(path) as handle:
            for line in tqdm(handle, desc=f"read {path.name}", leave=False):
                if self.limit and len(rows) >= self.limit:
                    break
                line = line.strip()
                if not line:
                    continue
                if suffix in {".json", ".jsonl"}:
                    try:
                        value = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(value, dict):
                        rows.append(value)
                    elif isinstance(value, list):
                        rows.extend(item for item in value if isinstance(item, dict))
                else:
                    parts = next(csv.reader([line], delimiter="\t" if "\t" in line else ","))
                    rows.append({f"col{index}": value for index, value in enumerate(parts)})
        return rows

    def _entity_frame(self, role: str) -> pd.DataFrame:
        records = self.read_records(self.find_file(role))
        return pd.DataFrame(records)

    def _relation_frame(self, role: str) -> pd.DataFrame:
        records = self.read_records(self.find_file(role, prefer_json=False))
        frame = pd.DataFrame(records)
        if frame.empty:
            return pd.DataFrame(columns=["head", "tail"])
        candidates = list(frame.columns)
        if {"start_id", "end_id"}.issubset(frame.columns):
            return frame.rename(columns={"start_id": "head", "end_id": "tail"})[["head", "tail"]]
        if {"head", "tail"}.issubset(frame.columns):
            return frame[["head", "tail"]]
        if len(candidates) >= 2:
            return frame.rename(columns={candidates[0]: "head", candidates[1]: "tail"})[["head", "tail"]]
        return pd.DataFrame(columns=["head", "tail"])

    def load_courses(self) -> pd.DataFrame:
        """Load course entity records."""
        return self._entity_frame("courses")

    def load_users(self) -> pd.DataFrame:
        """Load user entity records."""
        return self._entity_frame("users")

    def load_interactions(self) -> pd.DataFrame:
        """Load user-course enrollments, preserving timestamps from user entities."""
        users = self.load_users()
        rows: list[dict[str, Any]] = []
        if not users.empty:
            for record in users.to_dict("records"):
                user_id = first_present(record, ("id", "user_id", "student_id", "uid"))
                courses = record.get("course_order") or record.get("courses") or []
                times = record.get("enroll_time") or record.get("timestamps") or []
                if isinstance(courses, str):
                    continue
                for index, course_id in enumerate(courses):
                    rows.append(
                        {
                            "student_id": user_id,
                            "course_id": course_id,
                            "behavior": "enroll",
                            "score": "1",
                            "timestamp": times[index] if isinstance(times, list) and index < len(times) else "",
                        }
                    )
                    if self.limit and len(rows) >= self.limit:
                        return pd.DataFrame(rows)
        if rows:
            return pd.DataFrame(rows)
        rel = self._relation_frame("user_courses")
        return rel.rename(columns={"head": "student_id", "tail": "course_id"}).assign(
            behavior="enroll", score="1", timestamp=""
        )

    def load_concepts(self) -> pd.DataFrame:
        """Load concept entity records."""
        return self._entity_frame("concepts")

    def load_course_concepts(self) -> pd.DataFrame:
        """Load course-concept relation records."""
        return self._relation_frame("course_concepts")

    def load_course_videos(self) -> pd.DataFrame:
        """Load course-video relation records."""
        return self._relation_frame("course_videos")

    def load_video_concepts(self) -> pd.DataFrame:
        """Load video-concept relation records."""
        return self._relation_frame("video_concepts")

    def load_teacher_courses(self) -> pd.DataFrame:
        """Load teacher-course relation records."""
        return self._relation_frame("teacher_courses")

    def load_school_courses(self) -> pd.DataFrame:
        """Load school-course relation records."""
        return self._relation_frame("school_courses")

    def load_prerequisites(self) -> pd.DataFrame:
        """Load prerequisite relation records when a release provides them."""
        return self._relation_frame("prerequisites")

    def load_all(self) -> dict[str, pd.DataFrame]:
        """Load supported entities and relation tables."""
        return {
            "courses": self.load_courses(),
            "users": self.load_users(),
            "interactions": self.load_interactions(),
            "concepts": self.load_concepts(),
            "course_concepts": self.load_course_concepts(),
            "course_videos": self.load_course_videos(),
            "video_concepts": self.load_video_concepts(),
            "teacher_courses": self.load_teacher_courses(),
            "school_courses": self.load_school_courses(),
            "prerequisites": self.load_prerequisites(),
        }
