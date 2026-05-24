"""Semantic-graph course representation alignment."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.embeddings.encoder import l2_normalize
from src.utils.io import dump_json, ensure_dir, load_json, write_frame

try:
    import torch
    from torch import nn
    from torch.nn import functional as F
    from torch.utils.data import DataLoader, TensorDataset

    TORCH_AVAILABLE = True
except ModuleNotFoundError:
    torch = None
    nn = SimpleNamespace(Module=object)
    F = DataLoader = TensorDataset = None
    TORCH_AVAILABLE = False


class AlignmentProjection(nn.Module):
    """Two projection heads for semantic and graph course vectors."""

    def __init__(self, semantic_dim: int, graph_dim: int, out_dim: int) -> None:
        super().__init__()
        self.semantic = nn.Linear(semantic_dim, out_dim)
        self.graph = nn.Linear(graph_dim, out_dim)

    def forward(self, semantic: torch.Tensor, graph: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Return normalized aligned representations."""
        return F.normalize(self.semantic(semantic), dim=1), F.normalize(self.graph(graph), dim=1)


def align_from_artifacts(artifact_dir: str | Path, reports_dir: str | Path, epochs: int = 4, tau: float = 0.2, seed: int = 2026) -> dict:
    """Train InfoNCE projections or deterministic projection fallback."""
    target = ensure_dir(artifact_dir)
    semantic = np.load(target / "course_embeddings.npy").astype(np.float32)
    graph = np.load(target / "lightgcn_course_emb.npy").astype(np.float32)
    semantic_ids = load_json(target / "course_id_map.json")["course_ids"]
    graph_ids = load_json(target / "lightgcn_id_map.json")["course_ids"]
    sem_index = {value: index for index, value in enumerate(semantic_ids)}
    graph_index = {value: index for index, value in enumerate(graph_ids)}
    ids = [course_id for course_id in graph_ids if course_id in sem_index]
    sem_values = semantic[[sem_index[item] for item in ids]]
    graph_values = graph[[graph_index[item] for item in ids]]
    logs = []
    if TORCH_AVAILABLE:
        torch.manual_seed(seed)
        out_dim = min(128, max(8, graph_values.shape[1]))
        model = AlignmentProjection(sem_values.shape[1], graph_values.shape[1], out_dim)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        loader = DataLoader(TensorDataset(torch.tensor(sem_values), torch.tensor(graph_values)), batch_size=min(512, len(ids)), shuffle=True)
        for epoch in range(epochs):
            loss_sum = 0.0
            total = 0
            for sem_batch, graph_batch in loader:
                optimizer.zero_grad()
                sem_batch, graph_batch = model(sem_batch, graph_batch)
                logits = sem_batch @ graph_batch.T / tau
                labels = torch.arange(len(sem_batch))
                loss = F.cross_entropy(logits, labels)
                loss.backward()
                optimizer.step()
                loss_sum += float(loss.detach()) * len(sem_batch)
                total += len(sem_batch)
            logs.append({"epoch": epoch + 1, "info_nce_loss": loss_sum / max(1, total), "backend": "torch"})
        with torch.no_grad():
            aligned_sem, aligned_graph = model(torch.tensor(sem_values), torch.tensor(graph_values))
        aligned_semantic = aligned_sem.numpy()
        aligned_graph = aligned_graph.numpy()
        torch.save(model.state_dict(), target / "contrastive_projection.pt")
    else:
        rng = np.random.default_rng(seed)
        out_dim = min(max(8, graph_values.shape[1]), sem_values.shape[1], 128)
        projection = rng.normal(0, 1 / np.sqrt(sem_values.shape[1]), size=(sem_values.shape[1], out_dim)).astype(np.float32)
        graph_projection = rng.normal(0, 1 / np.sqrt(graph_values.shape[1]), size=(graph_values.shape[1], out_dim)).astype(np.float32)
        aligned_semantic = l2_normalize(sem_values @ projection)
        aligned_graph = l2_normalize(graph_values @ graph_projection)
        logs.append({"epoch": 0, "info_nce_loss": np.nan, "backend": "projection_fallback"})
    np.save(target / "aligned_course_semantic_emb.npy", aligned_semantic)
    np.save(target / "aligned_course_graph_emb.npy", aligned_graph)
    dump_json({"course_ids": ids}, target / "aligned_course_id_map.json")
    write_frame(pd.DataFrame(logs), Path(reports_dir) / "contrastive_training_log.csv")
    return {"course_ids": ids, "semantic": aligned_semantic, "graph": aligned_graph}
