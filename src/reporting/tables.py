"""Table generation helpers for experiment reports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.reporting.loaders import k_slice


METRIC_LABELS = {
    "precision": "Precision@10",
    "recall": "Recall@10",
    "ndcg": "NDCG@10",
    "mrr": "MRR@10",
    "hitrate": "HitRate@10",
    "coverage": "Coverage@10",
    "diversity": "Diversity@10",
    "concept_coverage": "ConceptCoverage@10",
}


def write_table(frame: pd.DataFrame, csv_path: str | Path, md_path: str | Path | None = None) -> None:
    """Write a DataFrame as CSV and Markdown."""
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(csv_path, index=False, encoding="utf-8")
    if md_path is not None:
        md_path = Path(md_path)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            text = frame.to_markdown(index=False)
        except Exception:
            text = _fallback_markdown(frame)
        md_path.write_text(text + "\n", encoding="utf-8")


def _fallback_markdown(frame: pd.DataFrame) -> str:
    """Render a simple Markdown table when tabulate is unavailable."""
    columns = [str(col) for col in frame.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in frame.itertuples(index=False):
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def main_result_table(results: pd.DataFrame) -> pd.DataFrame:
    """Build a K=10 main-result table with thesis-friendly labels."""
    data = k_slice(results, 10)
    if data.empty:
        return data
    columns = ["model"] + [col for col in METRIC_LABELS if col in data.columns]
    table = data[columns].copy()
    table = table.rename(columns={"model": "Model", **METRIC_LABELS})
    for col in table.columns:
        if col != "Model":
            table[col] = pd.to_numeric(table[col], errors="coerce").round(6)
    return table.sort_values("NDCG@10" if "NDCG@10" in table.columns else "Model", ascending=False)


def relative_improvement_table(results: pd.DataFrame, target: str = "LLM-SKGRec") -> pd.DataFrame:
    """Compute LLM-SKGRec relative improvement over selected baselines."""
    data = k_slice(results, 10)
    if data.empty or "model" not in data:
        return pd.DataFrame()
    target_rows = data[data["model"].astype(str) == target]
    if target_rows.empty:
        return pd.DataFrame()
    target_row = target_rows.iloc[0]
    baselines = ["LightGCN", "Semantic Embedding", "LightGCN + Semantic"]
    rows = []
    for baseline in baselines:
        base_rows = data[data["model"].astype(str) == baseline]
        if base_rows.empty:
            continue
        base = base_rows.iloc[0]
        row = {"baseline": baseline}
        for metric in ("recall", "ndcg", "mrr"):
            if metric in data.columns:
                base_value = float(base.get(metric, 0) or 0)
                target_value = float(target_row.get(metric, 0) or 0)
                row[f"{metric}@10_target"] = round(target_value, 6)
                row[f"{metric}@10_baseline"] = round(base_value, 6)
                row[f"{metric}@10_improvement_pct"] = round((target_value - base_value) / base_value * 100, 4) if base_value else None
        rows.append(row)
    return pd.DataFrame(rows)


def ablation_drop_table(ablation: pd.DataFrame) -> pd.DataFrame:
    """Compute ablation drops from Full LLM-SKGRec."""
    data = k_slice(ablation, 10)
    if data.empty or "model" not in data or "ndcg" not in data:
        return pd.DataFrame()
    full_rows = data[data["model"].astype(str).str.lower().eq("full llm-skgrec")]
    if full_rows.empty:
        full_rows = data[data["model"].astype(str).str.contains("Full", case=False, na=False)]
    if full_rows.empty:
        return pd.DataFrame()
    full = full_rows.iloc[0]
    rows = []
    for row in data.itertuples(index=False):
        values = row._asdict()
        name = str(values.get("model"))
        rows.append(
            {
                "variant": name,
                "recall@10": round(float(values.get("recall", 0) or 0), 6),
                "ndcg@10": round(float(values.get("ndcg", 0) or 0), 6),
                "mrr@10": round(float(values.get("mrr", 0) or 0), 6),
                "ndcg_drop": round(float(full.get("ndcg", 0) or 0) - float(values.get("ndcg", 0) or 0), 6),
                "is_anomaly": float(values.get("ndcg", 0) or 0) > float(full.get("ndcg", 0) or 0),
            }
        )
    return pd.DataFrame(rows)
