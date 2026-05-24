"""CPU BPR matrix factorization recommender implemented in PyTorch."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import svds
from tqdm import trange

from src.utils.io import dump_pickle, ensure_parent, load_pickle
from src.utils.seed import set_seed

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


def _svd_factors(matrix: sparse.csr_matrix, dim: int) -> tuple[np.ndarray, np.ndarray]:
    """Return deterministic low-rank interaction factors without sklearn."""
    if min(matrix.shape) <= 2:
        dense = matrix.toarray().astype(np.float32)
        return dense, np.eye(matrix.shape[1], dtype=np.float32)
    k = max(1, min(dim, min(matrix.shape) - 1))
    try:
        users, values, items_t = svds(matrix.astype(np.float32), k=k, random_state=0)
        order = np.argsort(values)[::-1]
        values = np.sqrt(np.maximum(values[order], 1e-8))
        return (users[:, order] * values).astype(np.float32), (items_t[order].T * values).astype(np.float32)
    except Exception:
        users, values, items_t = np.linalg.svd(matrix.toarray(), full_matrices=False)
        values = np.sqrt(np.maximum(values[:k], 1e-8))
        return (users[:, :k] * values).astype(np.float32), (items_t[:k].T * values).astype(np.float32)


class BPRMF(nn.Module):
    """User/course embeddings trained with pairwise BPR loss."""

    def __init__(self, num_users: int, num_items: int, embedding_dim: int = 48) -> None:
        super().__init__()
        self.user_embedding = nn.Embedding(num_users, embedding_dim)
        self.item_embedding = nn.Embedding(num_items, embedding_dim)
        nn.init.normal_(self.user_embedding.weight, std=0.05)
        nn.init.normal_(self.item_embedding.weight, std=0.05)

    def forward(self, users: torch.Tensor, items: torch.Tensor) -> torch.Tensor:
        """Return user-item dot products."""
        return (self.user_embedding(users) * self.item_embedding(items)).sum(dim=-1)


class BPRMFRecommender:
    """Mapping, training, persistence, and ranking wrapper for BPR-MF."""

    def __init__(self, embedding_dim: int = 48, seed: int = 2026) -> None:
        self.embedding_dim = embedding_dim
        self.seed = seed
        self.model: BPRMF | None = None
        self.user_ids: list[str] = []
        self.item_ids: list[str] = []
        self.user_index: dict[str, int] = {}
        self.item_index: dict[str, int] = {}
        self.seen: dict[str, set[str]] = {}
        self.user_factors: np.ndarray | None = None
        self.item_factors: np.ndarray | None = None

    def fit(
        self,
        train: pd.DataFrame,
        course_ids: list[str],
        epochs: int = 4,
        batch_size: int = 512,
        lr: float = 1e-3,
        weight_decay: float = 1e-4,
    ) -> list[dict[str, float]]:
        """Train BPR-MF with one sampled negative per positive per epoch."""
        set_seed(self.seed)
        self.user_ids = sorted(train["student_id"].astype(str).unique())
        self.item_ids = sorted(set(map(str, course_ids)))
        self.user_index = {value: index for index, value in enumerate(self.user_ids)}
        self.item_index = {value: index for index, value in enumerate(self.item_ids)}
        self.seen = {str(user): set(group["course_id"].astype(str)) for user, group in train.groupby("student_id")}
        if not TORCH_AVAILABLE:
            rows = [self.user_index[str(value)] for value in train["student_id"]]
            cols = [self.item_index[str(value)] for value in train["course_id"]]
            matrix = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(self.user_ids), len(self.item_ids)))
            self.user_factors, self.item_factors = _svd_factors(matrix, self.embedding_dim)
            return [{"epoch": 0, "loss": np.nan, "backend": "svd_fallback"}]
        user_tensor = torch.tensor([self.user_index[str(value)] for value in train["student_id"]], dtype=torch.long)
        pos_tensor = torch.tensor([self.item_index[str(value)] for value in train["course_id"]], dtype=torch.long)
        self.model = BPRMF(len(self.user_ids), len(self.item_ids), self.embedding_dim)
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr, weight_decay=weight_decay)
        rng = np.random.default_rng(self.seed)
        logs = []
        for epoch in trange(epochs, desc="BPR-MF", leave=False):
            negatives = []
            for user_id in train["student_id"].astype(str):
                choices = [index for index, item in enumerate(self.item_ids) if item not in self.seen[user_id]]
                negatives.append(int(rng.choice(choices)) if choices else 0)
            loader = DataLoader(TensorDataset(user_tensor, pos_tensor, torch.tensor(negatives)), batch_size=batch_size, shuffle=True)
            epoch_loss = 0.0
            for users, positives, negatives_batch in loader:
                optimizer.zero_grad()
                loss = -F.logsigmoid(self.model(users, positives) - self.model(users, negatives_batch)).mean()
                loss.backward()
                optimizer.step()
                epoch_loss += float(loss.detach()) * len(users)
            logs.append({"epoch": epoch + 1, "loss": epoch_loss / max(1, len(train))})
        return logs

    def score(self, student_id: str, course_id: str) -> float:
        """Predict a dot-product score."""
        if self.model is None or student_id not in self.user_index or course_id not in self.item_index:
            if self.user_factors is None or self.item_factors is None or student_id not in self.user_index or course_id not in self.item_index:
                return 0.0
            return float(self.user_factors[self.user_index[student_id]] @ self.item_factors[self.item_index[course_id]])
        with torch.no_grad():
            user = torch.tensor([self.user_index[student_id]])
            item = torch.tensor([self.item_index[course_id]])
            return float(self.model(user, item)[0])

    def recommend(self, student_id: str, top_k: int = 10, exclude_seen: bool = True) -> list[tuple[str, float]]:
        """Rank all known items for a known user."""
        if self.model is None and self.user_factors is not None and self.item_factors is not None and student_id in self.user_index:
            scores = self.item_factors @ self.user_factors[self.user_index[student_id]]
            seen = self.seen.get(student_id, set()) if exclude_seen else set()
            ranked = [(item, float(scores[index])) for index, item in enumerate(self.item_ids) if item not in seen]
            return sorted(ranked, key=lambda row: (-row[1], row[0]))[:top_k]
        if self.model is None or student_id not in self.user_index:
            return []
        with torch.no_grad():
            user_emb = self.model.user_embedding.weight[self.user_index[student_id]]
            scores = self.model.item_embedding.weight @ user_emb
        seen = self.seen.get(student_id, set()) if exclude_seen else set()
        ranked = [(item, float(scores[index])) for index, item in enumerate(self.item_ids) if item not in seen]
        return sorted(ranked, key=lambda row: (-row[1], row[0]))[:top_k]

    def save(self, path: str | Path) -> None:
        """Persist weights and id maps."""
        payload = {
            "state_dict": self.model.state_dict() if self.model is not None and TORCH_AVAILABLE else None,
            "embedding_dim": self.embedding_dim,
            "user_ids": self.user_ids,
            "item_ids": self.item_ids,
            "seen": {key: sorted(value) for key, value in self.seen.items()},
            "seed": self.seed,
            "user_factors": self.user_factors,
            "item_factors": self.item_factors,
            "backend": "torch" if self.model is not None and TORCH_AVAILABLE else "svd_fallback",
        }
        if payload["backend"] == "torch":
            torch.save(payload, ensure_parent(path))
        else:
            dump_pickle(payload, path)

    @classmethod
    def load(cls, path: str | Path) -> "BPRMFRecommender":
        """Load a persisted model on CPU."""
        payload = torch.load(path, map_location="cpu") if TORCH_AVAILABLE else load_pickle(path)
        rec = cls(payload["embedding_dim"], payload.get("seed", 2026))
        rec.user_ids, rec.item_ids = payload["user_ids"], payload["item_ids"]
        rec.user_index = {value: index for index, value in enumerate(rec.user_ids)}
        rec.item_index = {value: index for index, value in enumerate(rec.item_ids)}
        rec.seen = {key: set(value) for key, value in payload.get("seen", {}).items()}
        rec.user_factors = payload.get("user_factors")
        rec.item_factors = payload.get("item_factors")
        if payload.get("backend") == "torch" and TORCH_AVAILABLE:
            rec.model = BPRMF(len(rec.user_ids), len(rec.item_ids), rec.embedding_dim)
            rec.model.load_state_dict(payload["state_dict"])
            rec.model.eval()
        return rec
