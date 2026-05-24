"""Matplotlib figures for LLM-SKGRec reports."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def configure_matplotlib() -> None:
    """Use a conservative font configuration with Chinese fallback."""
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]


def save_figure(fig: plt.Figure, output: str | Path) -> None:
    """Save the same figure as PNG and PDF at 300 DPI."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output.with_suffix(".png"), dpi=300, bbox_inches="tight")
    fig.savefig(output.with_suffix(".pdf"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def bar_metric(frame: pd.DataFrame, metric: str, output: str | Path, title: str, ylabel: str | None = None) -> bool:
    """Draw a model-level metric bar chart."""
    if frame.empty or "model" not in frame or metric not in frame:
        return False
    data = frame[["model", metric]].copy()
    data[metric] = pd.to_numeric(data[metric], errors="coerce").fillna(0.0)
    data = data.sort_values(metric, ascending=False)
    fig, ax = plt.subplots(figsize=(max(7, len(data) * 0.9), 4.5))
    ax.bar(data["model"].astype(str), data[metric], color="#4C78A8")
    ax.set_title(title)
    ax.set_ylabel(ylabel or metric)
    ax.tick_params(axis="x", rotation=35)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, output)
    return True


def grouped_bar(frame: pd.DataFrame, group_col: str, value_col: str, output: str | Path, title: str) -> bool:
    """Draw grouped bars for cold-start style results."""
    if frame.empty or group_col not in frame or "model" not in frame or value_col not in frame:
        return False
    pivot = frame.pivot_table(index=group_col, columns="model", values=value_col, aggfunc="mean").fillna(0.0)
    if pivot.empty:
        return False
    fig, ax = plt.subplots(figsize=(max(8, len(pivot) * 1.4), 4.8))
    x = np.arange(len(pivot.index))
    width = 0.8 / max(1, len(pivot.columns))
    for index, col in enumerate(pivot.columns):
        ax.bar(x + index * width - 0.4 + width / 2, pivot[col], width=width, label=str(col))
    ax.set_xticks(x)
    ax.set_xticklabels([str(item) for item in pivot.index], rotation=20, ha="right")
    ax.set_title(title)
    ax.set_ylabel(value_col)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, output)
    return True


def heatmap(frame: pd.DataFrame, metrics: Iterable[str], output: str | Path, title: str) -> bool:
    """Draw a simple metric heatmap without seaborn."""
    if frame.empty or "model" not in frame:
        return False
    cols = [metric for metric in metrics if metric in frame.columns]
    if not cols:
        return False
    data = frame[["model", *cols]].copy()
    matrix = data[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(max(7, len(cols) * 1.1), max(4, len(data) * 0.45)))
    image = ax.imshow(matrix, aspect="auto", cmap="Blues")
    ax.set_xticks(np.arange(len(cols)))
    ax.set_xticklabels(cols, rotation=35, ha="right")
    ax.set_yticks(np.arange(len(data)))
    ax.set_yticklabels(data["model"].astype(str))
    ax.set_title(title)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{matrix[i, j]:.3f}", ha="center", va="center", fontsize=7)
    fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02)
    save_figure(fig, output)
    return True


def relative_improvement(improvement: pd.DataFrame, output: str | Path) -> bool:
    """Draw relative improvement percentages."""
    if improvement.empty or "baseline" not in improvement:
        return False
    metrics = [col for col in improvement.columns if col.endswith("_improvement_pct")]
    if not metrics:
        return False
    fig, ax = plt.subplots(figsize=(8, 4.8))
    x = np.arange(len(improvement))
    width = 0.8 / len(metrics)
    for index, metric in enumerate(metrics):
        values = pd.to_numeric(improvement[metric], errors="coerce").fillna(0.0)
        ax.bar(x + index * width - 0.4 + width / 2, values, width=width, label=metric.replace("_improvement_pct", ""))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(improvement["baseline"].astype(str), rotation=20, ha="right")
    ax.set_ylabel("Relative improvement (%)")
    ax.set_title("LLM-SKGRec Relative Improvement @10")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, output)
    return True


def histogram(frame: pd.DataFrame, value_col: str, group_col: str | None, output: str | Path, title: str) -> bool:
    """Draw a histogram, optionally split by group."""
    if frame.empty or value_col not in frame:
        return False
    fig, ax = plt.subplots(figsize=(7, 4.5))
    if group_col and group_col in frame:
        for group, subset in frame.groupby(group_col):
            values = pd.to_numeric(subset[value_col], errors="coerce").dropna()
            if len(values):
                ax.hist(values, bins=10, alpha=0.55, label=str(group))
        ax.legend(fontsize=8)
    else:
        values = pd.to_numeric(frame[value_col], errors="coerce").dropna()
        ax.hist(values, bins=10, alpha=0.75, color="#4C78A8")
    ax.set_title(title)
    ax.set_xlabel(value_col)
    ax.set_ylabel("count")
    save_figure(fig, output)
    return True


def pie_or_bar(counts: dict[str, float], output: str | Path, title: str) -> bool:
    """Draw a compact bar chart for category counts."""
    if not counts:
        return False
    labels = list(counts)
    values = [float(counts[key] or 0) for key in labels]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(labels, values, color="#72B7B2")
    ax.set_title(title)
    ax.tick_params(axis="x", rotation=25)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, output)
    return True


def line_loss(frame: pd.DataFrame, output: str | Path, title: str) -> bool:
    """Draw a training loss curve when epoch logs are available."""
    if frame.empty:
        return False
    loss_cols = [col for col in ("loss", "bce_loss", "kd_loss", "pairwise_loss", "info_nce_loss", "total_loss", "final_loss") if col in frame.columns]
    if not loss_cols:
        return False
    x = pd.to_numeric(frame["epoch"], errors="coerce") if "epoch" in frame.columns else np.arange(1, len(frame) + 1)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for col in loss_cols:
        ax.plot(x, pd.to_numeric(frame[col], errors="coerce"), marker="o", label=col)
    ax.set_title(title)
    ax.set_xlabel("epoch")
    ax.set_ylabel("loss")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    save_figure(fig, output)
    return True


def embedding_2d(embeddings: np.ndarray, labels: list[str], output: str | Path) -> bool:
    """Project course embeddings to two dimensions using PCA/SVD."""
    if embeddings.size == 0 or embeddings.shape[0] < 2:
        return False
    x = np.asarray(embeddings, dtype=float)
    x = x - x.mean(axis=0, keepdims=True)
    try:
        from sklearn.decomposition import PCA

        points = PCA(n_components=2, random_state=2026).fit_transform(x)
    except Exception:
        _, _, vt = np.linalg.svd(x, full_matrices=False)
        points = x @ vt[:2].T
    unique = {label: index for index, label in enumerate(sorted(set(labels)))}
    colors = [unique[label] for label in labels]
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    scatter = ax.scatter(points[:, 0], points[:, 1], c=colors, cmap="tab20", s=20, alpha=0.85)
    ax.set_title("Course Embeddings 2D Projection")
    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    if 1 < len(unique) <= 12:
        handles = scatter.legend_elements()[0]
        ax.legend(handles, list(unique), fontsize=7, loc="best")
    save_figure(fig, output)
    return True


def kg_sample(edges: pd.DataFrame, output: str | Path) -> bool:
    """Draw a small KG sample using networkx if available."""
    if edges.empty or not {"head", "relation", "tail"}.issubset(edges.columns):
        return False
    try:
        import networkx as nx
    except Exception:
        return False
    sample = edges[edges["relation"].astype(str).isin(["has_concept", "concept_prerequisite", "prerequisite_of", "related_to"])].head(30)
    if sample.empty:
        sample = edges.head(30)
    graph = nx.DiGraph()
    for row in sample.itertuples(index=False):
        graph.add_edge(str(row.head), str(row.tail), label=str(row.relation))
    if graph.number_of_edges() == 0:
        return False
    fig, ax = plt.subplots(figsize=(8, 6))
    pos = nx.spring_layout(graph, seed=2026, k=0.8)
    nx.draw_networkx_nodes(graph, pos, node_size=280, node_color="#A0CBE8", ax=ax)
    nx.draw_networkx_edges(graph, pos, arrows=True, alpha=0.45, ax=ax)
    nx.draw_networkx_labels(graph, pos, font_size=6, ax=ax)
    ax.set_title("Sample Course Knowledge Graph")
    ax.axis("off")
    save_figure(fig, output)
    return True
