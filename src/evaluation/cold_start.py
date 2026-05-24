"""Cold-start grouping utilities."""

from __future__ import annotations

import pandas as pd


def cold_start_groups(train: pd.DataFrame, test: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split test users by observed training-history length."""
    counts = train.groupby("student_id").size().to_dict()
    groups = {"observed_zero_or_one": [], "cold_few": [], "warm": []}
    for user_id in test["student_id"].astype(str).unique():
        count = int(counts.get(user_id, 0))
        key = "observed_zero_or_one" if count <= 1 else "cold_few" if count <= 3 else "warm"
        groups[key].append(user_id)
    return {key: test[test["student_id"].astype(str).isin(users)].copy() for key, users in groups.items()}
