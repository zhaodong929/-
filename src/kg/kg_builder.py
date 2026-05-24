"""Knowledge graph construction from normalized MOOCCube tables."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from pathlib import Path

import pandas as pd

from src.utils.io import dump_pickle, ensure_dir, read_frame, write_frame
from src.utils.text import split_tags


def related_course_edges(courses: pd.DataFrame, max_neighbors: int = 8) -> list[dict]:
    """Build weak related-course edges from category and tag overlap."""
    by_tag: dict[str, list[str]] = defaultdict(list)
    by_category: dict[str, list[str]] = defaultdict(list)
    for row in courses.itertuples(index=False):
        by_category[str(row.category)].append(str(row.course_id))
        for tag in split_tags(row.tags)[:10]:
            by_tag[tag].append(str(row.course_id))
    scores: dict[tuple[str, str], float] = defaultdict(float)
    for groups, weight in ((by_tag, 0.7), (by_category, 0.2)):
        for ids in groups.values():
            for left, right in combinations(sorted(set(ids))[:80], 2):
                scores[(left, right)] += weight
    per_course: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for (left, right), score in scores.items():
        per_course[left].append((right, score))
        per_course[right].append((left, score))
    edges = []
    for left, values in per_course.items():
        for right, score in sorted(values, key=lambda item: (-item[1], item[0]))[:max_neighbors]:
            edges.append({"head": f"course:{left}", "relation": "related_to", "tail": f"course:{right}", "weight": round(min(1.0, score), 4)})
    return edges


def build_kg(processed_dir: str | Path, artifact_dir: str | Path, report_dir: str | Path) -> pd.DataFrame:
    """Build KG edge CSV, graph pickle, and statistics report."""
    processed, artifacts, reports = Path(processed_dir), ensure_dir(artifact_dir), ensure_dir(report_dir)
    static_edges = read_frame(processed / "kg_static_edges.csv")
    train_edges = read_frame(processed / "kg_train_edges.csv")
    courses = read_frame(processed / "courses.csv")
    extra = pd.DataFrame(related_course_edges(courses))
    static_edges = pd.concat([static_edges, extra], ignore_index=True).drop_duplicates(["head", "relation", "tail"])
    edges = pd.concat([static_edges, train_edges], ignore_index=True).drop_duplicates(["head", "relation", "tail"])
    if "weight" not in edges:
        edges["weight"] = 1.0
    write_frame(static_edges, processed / "kg_static_edges.csv")
    write_frame(edges, processed / "kg_edges.csv")
    graph_object = {"edges": edges.to_dict("records")}
    try:
        import networkx as nx

        graph = nx.MultiDiGraph()
        for row in edges.itertuples(index=False):
            graph.add_edge(str(row.head), str(row.tail), relation=str(row.relation), weight=float(row.weight))
        graph_object = graph
    except Exception:
        pass
    dump_pickle(graph_object, artifacts / "kg_graph.pkl")
    relation_counts = edges["relation"].value_counts()
    node_count = len(set(edges["head"].astype(str)) | set(edges["tail"].astype(str)))
    lines = [
        "# KG Statistics",
        "",
        f"- Nodes: `{node_count}`",
        f"- Edges: `{len(edges)}`",
        "",
        "## Relations",
        "",
    ]
    lines.extend(f"- `{relation}`: {count}" for relation, count in relation_counts.items())
    lines.extend(
        [
            "",
            "## Related Course Rule",
            "",
            "- MOOCCube `prerequisite-dependency` is stored as concept-level `concept_prerequisite` edges.",
            "- `learned` edges come only from `train.csv`; validation and test interactions are not in the training KG.",
            "- Extra `related_to` edges are weak links from tag/concept overlap and same-category support.",
            "- Weak `related_to` edges are not converted into prerequisites.",
        ]
    )
    (reports / "kg_statistics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return edges
