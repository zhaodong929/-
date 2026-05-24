"""Model evaluation over shared recommendation splits."""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from src.evaluation.metrics import (
    coverage_at_k,
    hitrate_at_k,
    ild_diversity_at_k,
    mrr_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def evaluate_ranker(
    model_name: str,
    recommend: Callable[[str, int], list[tuple[str, float]] | list[str]],
    test: pd.DataFrame,
    catalog: set[str],
    ks: list[int],
    item_vectors: dict[str, np.ndarray] | None = None,
) -> pd.DataFrame:
    """Evaluate a user ranker on holdout interactions."""
    relevant = {str(user): set(group["course_id"].astype(str)) for user, group in test.groupby("student_id")}
    max_k = max(ks)
    rankings: dict[str, list[str]] = {}
    for user_id in relevant:
        raw = recommend(user_id, max_k)
        rankings[user_id] = [str(row[0]) if isinstance(row, tuple) else str(row) for row in raw]
    rows = []
    for k in ks:
        metrics = {
            "precision": [],
            "recall": [],
            "ndcg": [],
            "mrr": [],
            "hitrate": [],
        }
        for user_id, truth in relevant.items():
            ranked = rankings.get(user_id, [])
            metrics["precision"].append(precision_at_k(ranked, truth, k))
            metrics["recall"].append(recall_at_k(ranked, truth, k))
            metrics["ndcg"].append(ndcg_at_k(ranked, truth, k))
            metrics["mrr"].append(mrr_at_k(ranked, truth, k))
            metrics["hitrate"].append(hitrate_at_k(ranked, truth, k))
        row = {"model": model_name, "k": k}
        row.update({name: float(np.mean(values)) if values else 0.0 for name, values in metrics.items()})
        row["coverage"] = coverage_at_k(rankings, catalog, k)
        row["diversity"] = ild_diversity_at_k(rankings, item_vectors or {}, k)
        rows.append(row)
    return pd.DataFrame(rows)
