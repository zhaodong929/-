"""LightGCN for user-course bipartite recommendation."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy import sparse
from tqdm import trange

from src.utils.io import dump_json, dump_pickle, ensure_parent, load_pickle
from src.utils.seed import set_seed
from src.models.bpr_mf import _svd_factors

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


class LightGCN(nn.Module):
    """Sparse normalized-adjacency LightGCN encoder."""

    def __init__(self, num_users: int, num_items: int, dim: int = 48, layers: int = 2) -> None:
        super().__init__()
        self.num_users = num_users
        self.num_items = num_items
        self.layers = layers
        self.embedding = nn.Embedding(num_users + num_items, dim)
        nn.init.normal_(self.embedding.weight, std=0.05)

    def propagate(self, adjacency: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Average layer-zero and graph-propagated node embeddings."""
        embeddings = [self.embedding.weight]
        current = embeddings[0]
        for _ in range(self.layers):
            current = torch.sparse.mm(adjacency, current)
            embeddings.append(current)
        stacked = torch.stack(embeddings).mean(dim=0)
        return stacked[: self.num_users], stacked[self.num_users :]


def normalized_bipartite_adjacency(user_indices: np.ndarray, item_indices: np.ndarray, num_users: int, num_items: int) -> torch.Tensor:
    """Build symmetric D^-1/2 A D^-1/2 sparse adjacency."""
    if not TORCH_AVAILABLE:
        raise RuntimeError("Torch sparse adjacency requested without torch.")
    items = item_indices + num_users
    row = np.concatenate([user_indices, items])
    col = np.concatenate([items, user_indices])
    degree = np.bincount(row, minlength=num_users + num_items).astype(np.float32)
    values = 1.0 / np.sqrt(np.maximum(degree[row], 1.0) * np.maximum(degree[col], 1.0))
    indices = torch.tensor(np.vstack([row, col]), dtype=torch.long)
    return torch.sparse_coo_tensor(indices, torch.tensor(values), (num_users + num_items, num_users + num_items)).coalesce()


class LightGCNRecommender:
    """Train, export, load, and rank with LightGCN embeddings."""

    def __init__(self, dim: int = 48, layers: int = 2, seed: int = 2026) -> None:
        self.dim = dim
        self.layers = layers
        self.seed = seed
        self.model: LightGCN | None = None
        self.adjacency: torch.Tensor | None = None
        self.user_ids: list[str] = []
        self.item_ids: list[str] = []
        self.user_index: dict[str, int] = {}
        self.item_index: dict[str, int] = {}
        self.seen: dict[str, set[str]] = {}
        self.user_embeddings: np.ndarray | None = None
        self.item_embeddings: np.ndarray | None = None

    def fit(self, train: pd.DataFrame, course_ids: list[str], epochs: int = 4, batch_size: int = 512, lr: float = 1e-3) -> list[dict[str, float]]:
        """Fit LightGCN with sampled-negative BPR loss."""
        set_seed(self.seed)
        self.user_ids = sorted(train["student_id"].astype(str).unique())
        self.item_ids = sorted(set(map(str, course_ids)))
        self.user_index = {value: index for index, value in enumerate(self.user_ids)}
        self.item_index = {value: index for index, value in enumerate(self.item_ids)}
        users = np.array([self.user_index[str(value)] for value in train["student_id"]], dtype=np.int64)
        items = np.array([self.item_index[str(value)] for value in train["course_id"]], dtype=np.int64)
        self.seen = {str(user): set(group["course_id"].astype(str)) for user, group in train.groupby("student_id")}
        if not TORCH_AVAILABLE:
            matrix = sparse.csr_matrix((np.ones(len(users)), (users, items)), shape=(len(self.user_ids), len(self.item_ids)))
            self.user_embeddings, self.item_embeddings = _svd_factors(matrix, self.dim)
            return [{"epoch": 0, "loss": np.nan, "backend": "svd_graph_fallback"}]
        self.adjacency = normalized_bipartite_adjacency(users, items, len(self.user_ids), len(self.item_ids))
        self.model = LightGCN(len(self.user_ids), len(self.item_ids), self.dim, self.layers)
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        rng = np.random.default_rng(self.seed)
        logs = []
        user_tensor = torch.tensor(users)
        pos_tensor = torch.tensor(items)
        for epoch in trange(epochs, desc="LightGCN", leave=False):
            negatives = []
            for user_id in train["student_id"].astype(str):
                choices = [index for index, item in enumerate(self.item_ids) if item not in self.seen[user_id]]
                negatives.append(int(rng.choice(choices)) if choices else 0)
            loader = DataLoader(TensorDataset(user_tensor, pos_tensor, torch.tensor(negatives)), batch_size=batch_size, shuffle=True)
            epoch_loss = 0.0
            for batch_users, positives, negatives_batch in loader:
                optimizer.zero_grad()
                user_emb, item_emb = self.model.propagate(self.adjacency)
                pos = (user_emb[batch_users] * item_emb[positives]).sum(dim=1)
                neg = (user_emb[batch_users] * item_emb[negatives_batch]).sum(dim=1)
                loss = -F.logsigmoid(pos - neg).mean()
                loss.backward()
                optimizer.step()
                epoch_loss += float(loss.detach()) * len(batch_users)
            logs.append({"epoch": epoch + 1, "loss": epoch_loss / max(1, len(train))})
        self.refresh_embeddings()
        return logs

    def refresh_embeddings(self) -> None:
        """Cache propagated NumPy embeddings."""
        if self.model is None or self.adjacency is None:
            return
        self.model.eval()
        with torch.no_grad():
            users, items = self.model.propagate(self.adjacency)
        self.user_embeddings = users.numpy()
        self.item_embeddings = items.numpy()

    def score(self, student_id: str, course_id: str) -> float:
        """Return graph dot-product score."""
        if self.user_embeddings is None or self.item_embeddings is None:
            self.refresh_embeddings()
        if student_id not in self.user_index or course_id not in self.item_index:
            return 0.0
        return float(self.user_embeddings[self.user_index[student_id]] @ self.item_embeddings[self.item_index[course_id]])

    def recommend(self, student_id: str, top_k: int = 10, exclude_seen: bool = True) -> list[tuple[str, float]]:
        """Rank known courses by graph score."""
        if self.user_embeddings is None or self.item_embeddings is None:
            self.refresh_embeddings()
        if student_id not in self.user_index or self.item_embeddings is None or self.user_embeddings is None:
            return []
        scores = self.item_embeddings @ self.user_embeddings[self.user_index[student_id]]
        seen = self.seen.get(student_id, set()) if exclude_seen else set()
        rows = [(item, float(scores[index])) for index, item in enumerate(self.item_ids) if item not in seen]
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:top_k]

    def save(self, artifact_dir: str | Path) -> None:
        """Persist weights, id maps, and exported embeddings."""
        if self.item_embeddings is None or self.user_embeddings is None:
            raise RuntimeError("fit the model before saving")
        target = Path(artifact_dir)
        target.mkdir(parents=True, exist_ok=True)
        self.refresh_embeddings()
        np.save(target / "lightgcn_user_emb.npy", self.user_embeddings)
        np.save(target / "lightgcn_course_emb.npy", self.item_embeddings)
        dump_json({"user_ids": self.user_ids, "course_ids": self.item_ids}, target / "lightgcn_id_map.json")
        payload = {
            "state_dict": self.model.state_dict() if self.model is not None and TORCH_AVAILABLE else None,
            "dim": self.dim,
            "layers": self.layers,
            "user_ids": self.user_ids,
            "item_ids": self.item_ids,
            "seen": {key: sorted(value) for key, value in self.seen.items()},
            "backend": "torch" if self.model is not None and TORCH_AVAILABLE else "svd_graph_fallback",
        }
        if payload["backend"] == "torch":
            torch.save(payload, ensure_parent(target / "lightgcn.pt"))
        else:
            dump_pickle(payload, target / "lightgcn.pt")

    @classmethod
    def from_artifacts(cls, artifact_dir: str | Path) -> "LightGCNRecommender":
        """Load exported embeddings for inference without adjacency rebuild."""
        target = Path(artifact_dir)
        payload = torch.load(target / "lightgcn.pt", map_location="cpu") if TORCH_AVAILABLE else load_pickle(target / "lightgcn.pt")
        rec = cls(payload["dim"], payload["layers"])
        rec.user_ids, rec.item_ids = payload["user_ids"], payload["item_ids"]
        rec.user_index = {value: index for index, value in enumerate(rec.user_ids)}
        rec.item_index = {value: index for index, value in enumerate(rec.item_ids)}
        rec.seen = {key: set(value) for key, value in payload.get("seen", {}).items()}
        rec.user_embeddings = np.load(target / "lightgcn_user_emb.npy")
        rec.item_embeddings = np.load(target / "lightgcn_course_emb.npy")
        return rec
