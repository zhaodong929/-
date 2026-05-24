"""User-level sampling utilities for paper-scale experiments."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


STRATA = {
    "cold": lambda count: count <= 2,
    "few": lambda count: 3 <= count <= 5,
    "medium": lambda count: 6 <= count <= 10,
    "warm": lambda count: count > 10,
}
BALANCED_STRATA_QUOTAS = {"cold": 0.2, "few": 0.3, "medium": 0.3, "warm": 0.2}


@dataclass
class SamplingResult:
    """Sampled interaction table and provenance statistics."""

    interactions: pd.DataFrame
    selected_users: set[str]
    report: dict[str, Any]


def _target_user_count(raw_users: int, sample_frac: float, sample_max_users: int) -> int:
    """Apply fraction first and max cap second."""
    frac_count = int(np.floor(raw_users * max(0.0, float(sample_frac)))) if sample_frac else raw_users
    if frac_count <= 0:
        frac_count = raw_users
    if sample_max_users > 0:
        frac_count = min(frac_count, int(sample_max_users))
    return min(raw_users, max(1, frac_count))


def _allocate_quotas(stratum_users: dict[str, list[str]], target: int, strategy: str = "stratified_user") -> dict[str, int]:
    """Allocate target users proportionally and redistribute unused capacity."""
    raw_counts = {name: len(users) for name, users in stratum_users.items()}
    raw_total = sum(raw_counts.values())
    if raw_total == 0:
        return {name: 0 for name in stratum_users}
    if strategy == "balanced_stratified_user":
        desired = {name: target * BALANCED_STRATA_QUOTAS.get(name, 0.0) for name in stratum_users}
    else:
        desired = {name: target * raw_counts[name] / raw_total for name in stratum_users}
    quotas = {name: min(raw_counts[name], int(np.floor(desired[name]))) for name in stratum_users}
    while sum(quotas.values()) < target:
        remaining = {name: raw_counts[name] - quotas[name] for name in stratum_users if raw_counts[name] > quotas[name]}
        if not remaining:
            break
        proportions = {name: desired.get(name, 0.0) - quotas[name] for name in remaining}
        if all(value <= 0 for value in proportions.values()):
            proportions = {name: raw_counts[name] - quotas[name] for name in remaining}
        chosen = sorted(proportions, key=lambda name: (-proportions[name], name))[0]
        quotas[chosen] += 1
    return quotas


def stratified_user_sample(
    interactions: pd.DataFrame,
    sample_frac: float = 0.33,
    sample_max_users: int = 10000,
    sample_seed: int = 2026,
    sample_strategy: str = "stratified_user",
) -> SamplingResult:
    """Sample user ids by history-size strata and keep full selected histories."""
    if sample_strategy not in {"stratified_user", "balanced_stratified_user"}:
        raise ValueError(f"Unsupported sample_strategy: {sample_strategy}")
    if interactions.empty:
        return SamplingResult(interactions.copy(), set(), {"sample_strategy": sample_strategy})
    frame = interactions.copy()
    frame["student_id"] = frame["student_id"].astype(str)
    counts = frame.groupby("student_id")["course_id"].count().astype(int)
    raw_users = int(counts.shape[0])
    raw_interactions = int(len(frame))
    target = _target_user_count(raw_users, sample_frac, sample_max_users)
    stratum_users: dict[str, list[str]] = {}
    for name, predicate in STRATA.items():
        stratum_users[name] = sorted(counts[counts.apply(predicate)].index.astype(str).tolist())
    quotas = _allocate_quotas(stratum_users, target, sample_strategy)
    rng = np.random.default_rng(sample_seed)
    selected: set[str] = set()
    stratum_sampled: dict[str, int] = {}
    for name, users in stratum_users.items():
        quota = min(quotas.get(name, 0), len(users))
        if quota <= 0:
            chosen: list[str] = []
        elif quota >= len(users):
            chosen = users
        else:
            chosen = sorted(rng.choice(np.array(users), size=quota, replace=False).astype(str).tolist())
        selected.update(chosen)
        stratum_sampled[name] = len(chosen)
    if len(selected) > target:
        selected = set(sorted(selected)[:target])
    sampled = frame[frame["student_id"].isin(selected)].copy()
    report: dict[str, Any] = {
        "sample_strategy": sample_strategy,
        "sample_frac": float(sample_frac),
        "sample_max_users": int(sample_max_users),
        "sample_seed": int(sample_seed),
        "raw_users": raw_users,
        "selected_users_before_filter": len(selected),
        "sampled_users": int(sampled["student_id"].nunique()),
        "raw_interactions": raw_interactions,
        "sampled_interactions": int(len(sampled)),
        "strata_raw": {name: len(users) for name, users in stratum_users.items()},
        "strata_sampled": stratum_sampled,
        "balanced_target_distribution": BALANCED_STRATA_QUOTAS if sample_strategy == "balanced_stratified_user" else {},
    }
    return SamplingResult(sampled, selected, report)


def write_sampling_report(path: str | Path, stats: dict[str, Any]) -> None:
    """Write a Markdown sampling report for paper_subset/sampled_full."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    strata_raw = stats.get("strata_raw", {})
    strata_sampled = stats.get("strata_sampled", {})
    lines = [
        "# Sampling Report",
        "",
        "当前实验使用 paper_subset / sampled_full 分层用户抽样模式，保留全量课程与课程知识图谱，但不是全量 199,199 用户实验。",
        "",
        f"- raw_users: `{stats.get('raw_users', 0)}`",
        f"- sampled_users: `{stats.get('sampled_users', 0)}`",
        f"- raw_interactions: `{stats.get('raw_interactions', 0)}`",
        f"- sampled_interactions: `{stats.get('sampled_interactions', 0)}`",
        f"- raw_courses: `{stats.get('raw_courses', 0)}`",
        f"- retained_courses: `{stats.get('retained_courses', 0)}`",
        f"- raw_kg_edges: `{stats.get('raw_kg_edges', 0)}`",
        f"- retained_kg_edges: `{stats.get('retained_kg_edges', 0)}`",
        f"- sample_strategy: `{stats.get('sample_strategy', '')}`",
        f"- sample_frac: `{stats.get('sample_frac', '')}`",
        f"- sample_max_users: `{stats.get('sample_max_users', '')}`",
        f"- sample_seed: `{stats.get('sample_seed', '')}`",
        f"- keep_all_courses: `{stats.get('keep_all_courses', True)}`",
        f"- keep_all_course_kg: `{stats.get('keep_all_course_kg', True)}`",
        f"- cold 原始用户数: `{strata_raw.get('cold', 0)}`",
        f"- cold 抽样用户数: `{strata_sampled.get('cold', 0)}`",
        f"- few 原始用户数: `{strata_raw.get('few', 0)}`",
        f"- few 抽样用户数: `{strata_sampled.get('few', 0)}`",
        f"- medium 原始用户数: `{strata_raw.get('medium', 0)}`",
        f"- medium 抽样用户数: `{strata_sampled.get('medium', 0)}`",
        f"- warm 原始用户数: `{strata_raw.get('warm', 0)}`",
        f"- warm 抽样用户数: `{strata_sampled.get('warm', 0)}`",
        f"- train interactions: `{stats.get('train_interactions', 0)}`",
        f"- valid interactions: `{stats.get('valid_interactions', 0)}`",
        f"- test interactions: `{stats.get('test_interactions', 0)}`",
        f"- course coverage: `{stats.get('course_coverage', 0):.6f}`",
        f"- interaction retention ratio: `{stats.get('interaction_retention_ratio', 0):.6f}`",
        f"- filtered_out_users: `{stats.get('filtered_out_users', 0)}`",
        f"- filtered_out_interactions: `{stats.get('filtered_out_interactions', 0)}`",
        f"- filter_rules: `{stats.get('filter_rules', '')}`",
        "",
        "说明：抽样以 user_id 为单位完成，未随机抽 interaction 行；被抽中用户的完整交互序列在抽样阶段被保留，随后重新执行 train / valid / test 划分。",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.with_suffix(".json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
