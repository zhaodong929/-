"""SQLite persistence for demo courses, interactions, logs, and feedback."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from src.utils.io import ensure_parent, read_frame


SCHEMA = """
CREATE TABLE IF NOT EXISTS course (
 course_id TEXT PRIMARY KEY, course_name TEXT, description TEXT, category TEXT,
 difficulty TEXT, popularity REAL, tags TEXT, embedding_path TEXT
);
CREATE TABLE IF NOT EXISTS student (
 student_id TEXT PRIMARY KEY, major TEXT, grade TEXT, interests TEXT, career_goal TEXT, profile_json TEXT
);
CREATE TABLE IF NOT EXISTS interaction (
 student_id TEXT, course_id TEXT, behavior TEXT, score REAL, timestamp TEXT
);
CREATE TABLE IF NOT EXISTS kg_edge (
 head TEXT, relation TEXT, tail TEXT, weight REAL
);
CREATE TABLE IF NOT EXISTS recommendation_log (
 id INTEGER PRIMARY KEY AUTOINCREMENT, student_input TEXT, recommended_courses TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS feedback (
 id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT, course_id TEXT, feedback TEXT, created_at TEXT
);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    """Open a SQLite database and ensure parent directory."""
    return sqlite3.connect(ensure_parent(path))


def init_database(db_path: str | Path, processed_dir: str | Path, embedding_path: str = "artifacts/course_embeddings.npy") -> None:
    """Create schema and load current processed CSV snapshots."""
    courses = read_frame(Path(processed_dir) / "courses.csv")
    students = read_frame(Path(processed_dir) / "students.csv")
    interactions = read_frame(Path(processed_dir) / "interactions.csv")
    edges = read_frame(Path(processed_dir) / "kg_edges.csv")
    with connect(db_path) as connection:
        connection.executescript(SCHEMA)
        connection.execute("DELETE FROM course")
        connection.execute("DELETE FROM student")
        connection.execute("DELETE FROM interaction")
        connection.execute("DELETE FROM kg_edge")
        connection.executemany(
            "INSERT INTO course VALUES (?,?,?,?,?,?,?,?)",
            [(row.course_id, row.course_name, row.description, row.category, row.difficulty, float(row.popularity or 0), row.tags, embedding_path) for row in courses.itertuples(index=False)],
        )
        connection.executemany(
            "INSERT INTO student VALUES (?,?,?,?,?,?)",
            [(row.student_id, row.major, row.grade, row.interests, row.career_goal, row.profile_json) for row in students.itertuples(index=False)],
        )
        connection.executemany(
            "INSERT INTO interaction VALUES (?,?,?,?,?)",
            [(row.student_id, row.course_id, row.behavior, float(row.score or 0), row.timestamp) for row in interactions.itertuples(index=False)],
        )
        connection.executemany(
            "INSERT INTO kg_edge VALUES (?,?,?,?)",
            [(row.head, row.relation, row.tail, float(row.weight or 0)) for row in edges.itertuples(index=False)],
        )


def log_recommendation(db_path: str | Path, student_input: dict, recommendations: list[dict]) -> None:
    """Persist one recommendation response."""
    with connect(db_path) as connection:
        connection.execute(
            "INSERT INTO recommendation_log (student_input, recommended_courses, created_at) VALUES (?,?,?)",
            (json.dumps(student_input, ensure_ascii=False), json.dumps(recommendations, ensure_ascii=False), datetime.now().isoformat()),
        )


def save_feedback(db_path: str | Path, student_id: str, course_id: str, feedback: str) -> None:
    """Persist one binary or textual course feedback event."""
    with connect(db_path) as connection:
        connection.execute(
            "INSERT INTO feedback (student_id, course_id, feedback, created_at) VALUES (?,?,?,?)",
            (student_id, course_id, feedback, datetime.now().isoformat()),
        )
