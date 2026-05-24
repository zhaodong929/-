"""Leave-one-out and random interaction splitting."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SplitResult:
    """Normalized recommendation split frames."""

    train: pd.DataFrame
    valid: pd.DataFrame
    test: pd.DataFrame


def split_interactions(
    interactions: pd.DataFrame,
    min_user_interactions: int = 2,
    seed: int = 2026,
) -> SplitResult:
    """Hold out test and optional validation interactions per user."""
    if interactions.empty:
        empty = interactions.copy()
        return SplitResult(empty, empty, empty)
    frame = interactions.drop_duplicates(["student_id", "course_id"]).copy()
    frame["timestamp_parsed"] = pd.to_datetime(frame.get("timestamp", ""), errors="coerce")
    sizes = frame.groupby("student_id")["course_id"].transform("count")
    frame = frame[sizes >= max(2, min_user_interactions)].copy()
    rng = np.random.default_rng(seed)
    train_parts, valid_parts, test_parts = [], [], []
    use_time = frame["timestamp_parsed"].notna().any()
    for _, group in frame.groupby("student_id", sort=False):
        if use_time and group["timestamp_parsed"].notna().any():
            ordered = group.sort_values(["timestamp_parsed", "course_id"], na_position="first")
        else:
            ordered = group.iloc[rng.permutation(len(group))]
        test_parts.append(ordered.tail(1))
        if len(ordered) >= 3:
            valid_parts.append(ordered.iloc[-2:-1])
            train_parts.append(ordered.iloc[:-2])
        else:
            train_parts.append(ordered.iloc[:-1])
    keep = [column for column in interactions.columns if column in frame.columns]
    empty = interactions.head(0)[keep]
    concat = lambda parts: pd.concat(parts, ignore_index=True)[keep] if parts else empty.copy()
    return SplitResult(concat(train_parts), concat(valid_parts), concat(test_parts))
