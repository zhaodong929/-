"""Distilled ranking feature builder and reranker."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.embeddings.encoder import SemanticEncoder, l2_normalize
from src.embeddings.vector_index import VectorIndex
from src.kg.graph_features import GraphFeatureStore
from src.models.lightgcn import LightGCNRecommender
from src.utils.io import dump_pickle, load_json, load_pickle, read_frame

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


FEATURE_NAMES = [
    "semantic_score",
    "graph_score",
    "prereq_score",
    "popularity",
    "difficulty_match",
    "tag_overlap",
    "category_match",
]


class FeatureBuilder:
    """Build semantic, graph, and KG features for reranking."""

    def __init__(self, processed_dir: str | Path, artifact_dir: str | Path) -> None:
        self.processed_dir = Path(processed_dir)
        self.artifact_dir = Path(artifact_dir)
        self.courses = read_frame(self.processed_dir / "courses.csv")
        self.students = read_frame(self.processed_dir / "students.csv") if (self.processed_dir / "students.csv").exists() else pd.DataFrame()
        self.edges = read_frame(self.processed_dir / "kg_edges.csv")
        self.train = read_frame(self.processed_dir / "train.csv")
        self.course_lookup = {str(row.course_id): row._asdict() for row in self.courses.itertuples(index=False)}
        self.history = {str(user): group["course_id"].astype(str).tolist() for user, group in self.train.groupby("student_id")}
        self.student_profiles = {}
        if not self.students.empty and "profile_json" in self.students:
            for row in self.students.itertuples(index=False):
                self.student_profiles[str(row.student_id)] = str(getattr(row, "profile_json", "{}") or "{}")
        self.graph_features = GraphFeatureStore(self.courses, self.edges)
        self.popular_ids = sorted(
            self.course_lookup,
            key=lambda course_id: (
                -float(self.course_lookup[course_id].get("popularity_train", self.course_lookup[course_id].get("popularity", 0)) or 0),
                course_id,
            ),
        )
        self.semantic_ids = load_json(self.artifact_dir / "course_id_map.json", {"course_ids": self.courses["course_id"].astype(str).tolist()})["course_ids"]
        if (self.artifact_dir / "course_embeddings.npy").exists():
            self.semantic_vectors = l2_normalize(np.load(self.artifact_dir / "course_embeddings.npy").astype(np.float32))
        else:
            self.semantic_vectors = np.eye(len(self.semantic_ids), dtype=np.float32)
        self.semantic_index = {str(value): index for index, value in enumerate(self.semantic_ids)}
        self.aligned_semantic = None
        self.aligned_index: dict[str, int] = {}
        aligned_path = self.artifact_dir / "aligned_course_semantic_emb.npy"
        aligned_map = load_json(self.artifact_dir / "aligned_course_id_map.json", {})
        if aligned_path.exists() and aligned_map.get("course_ids"):
            self.aligned_semantic = l2_normalize(np.load(aligned_path).astype(np.float32))
            self.aligned_index = {str(value): index for index, value in enumerate(aligned_map["course_ids"])}
        self.encoder = SemanticEncoder.load(self.artifact_dir)
        self.vector_index = VectorIndex(self.semantic_ids, self.semantic_vectors).build()
        try:
            self.lightgcn = LightGCNRecommender.from_artifacts(self.artifact_dir)
        except Exception:
            self.lightgcn = None

    def user_history(self, student_id: str, history_override: list[str] | None = None) -> list[str]:
        """Return the active history for feature construction."""
        return [str(item) for item in history_override] if history_override is not None else self.history.get(str(student_id), [])

    def profile_vector(self, student_id: str, profile_text: str = "", history_override: list[str] | None = None) -> np.ndarray:
        """Encode a profile or average historical course semantic vectors."""
        if profile_text:
            return self.encoder.transform([profile_text])[0]
        indices = [self.semantic_index[item] for item in self.user_history(student_id, history_override) if item in self.semantic_index]
        if indices:
            return l2_normalize(self.semantic_vectors[indices].mean(axis=0, keepdims=True))[0]
        return np.zeros(self.semantic_vectors.shape[1], dtype=np.float32)

    def candidate_sources(
        self,
        student_id: str,
        profile_text: str = "",
        top_n: int = 30,
        history_override: list[str] | None = None,
        use_semantic_recall: bool = True,
        use_graph_recall: bool = True,
        use_popularity_recall: bool = True,
    ) -> dict[str, list[str]]:
        """Merge semantic, graph, and popularity recall candidates with source labels."""
        top_n = max(1, int(top_n))
        semantic = [
            course_id
            for course_id, _ in self.vector_index.search(self.profile_vector(student_id, profile_text, history_override)[None, :], top_n)[0]
        ] if use_semantic_recall else []
        graph = [course_id for course_id, _ in self.lightgcn.recommend(str(student_id), top_n)] if self.lightgcn and use_graph_recall else []
        seen = set(self.user_history(student_id, history_override))
        sources: dict[str, list[str]] = {}
        recall_blocks = [("semantic", semantic), ("graph", graph)]
        if use_popularity_recall:
            recall_blocks.append(("popularity", self.popular_ids))
        for source, values in recall_blocks:
            for course_id in values:
                if course_id in seen:
                    continue
                sources.setdefault(course_id, [])
                if source not in sources[course_id]:
                    sources[course_id].append(source)
                if len(sources) >= top_n and source == "popularity":
                    break
            if source == "popularity" and len(sources) >= top_n:
                break
        return dict(list(sources.items())[:top_n])

    def candidate_ids(self, student_id: str, profile_text: str = "", top_n: int = 30) -> list[str]:
        """Return merged candidate ids from semantic, graph, and popularity recall."""
        return list(self.candidate_sources(student_id, profile_text, top_n).keys())

    def _semantic_score(
        self,
        student_id: str,
        course_id: str,
        profile_text: str,
        use_contrastive: bool = True,
        history_override: list[str] | None = None,
    ) -> float:
        if course_id not in self.semantic_index:
            return 0.0
        score = float(self.profile_vector(student_id, profile_text, history_override) @ self.semantic_vectors[self.semantic_index[course_id]])
        score = (score + 1.0) / 2.0
        history = [item for item in self.user_history(student_id, history_override) if item in self.aligned_index]
        if use_contrastive and self.aligned_semantic is not None and history and course_id in self.aligned_index:
            vector = l2_normalize(self.aligned_semantic[[self.aligned_index[item] for item in history]].mean(axis=0, keepdims=True))[0]
            aligned = (float(vector @ self.aligned_semantic[self.aligned_index[course_id]]) + 1.0) / 2.0
            score = 0.65 * score + 0.35 * aligned
        return score

    def _graph_score(self, student_id: str, course_id: str) -> float:
        raw = self.lightgcn.score(str(student_id), str(course_id)) if self.lightgcn else 0.0
        return float(1.0 / (1.0 + np.exp(-np.clip(raw, -20, 20))))

    def feature_dict(
        self,
        student_id: str,
        course_id: str,
        profile_text: str = "",
        teacher_score: float = 0.0,
        use_contrastive: bool = True,
        history_override: list[str] | None = None,
    ) -> dict[str, float]:
        """Compute eight ranking features."""
        values = self.graph_features.features(self.user_history(student_id, history_override), str(course_id))
        values.update(
            {
                "semantic_score": self._semantic_score(str(student_id), str(course_id), profile_text, use_contrastive, history_override),
                "graph_score": self._graph_score(str(student_id), str(course_id)),
            }
        )
        return {name: float(values.get(name, 0.0)) for name in FEATURE_NAMES}


class TorchRanker(nn.Module):
    """Small MLP student reranker."""

    def __init__(self, feature_dim: int) -> None:
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(feature_dim, 24), nn.ReLU(), nn.Linear(24, 8), nn.ReLU(), nn.Linear(8, 1))

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        """Return ranking logits."""
        return self.layers(values).squeeze(-1)


class DistilledReranker:
    """MLP reranker with numpy linear fallback when Torch is absent."""

    def __init__(self, kd_lambda: float = 0.25, seed: int = 2026) -> None:
        self.kd_lambda = kd_lambda
        self.seed = seed
        self.model = TorchRanker(len(FEATURE_NAMES)) if TORCH_AVAILABLE else None
        self.weights = np.zeros(len(FEATURE_NAMES), dtype=np.float32)
        self.bias = 0.0

    def fit(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        teachers: np.ndarray,
        epochs: int = 4,
        batch_size: int = 512,
        pair_indices: np.ndarray | None = None,
        pairwise_lambda: float = 0.0,
    ) -> list[dict]:
        """Optimize BCE, teacher-score MSE distillation, and optional pairwise ranking loss."""
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(labels, dtype=np.float32)
        t = np.asarray(teachers, dtype=np.float32)
        logs = []
        if TORCH_AVAILABLE and self.model is not None:
            torch.manual_seed(self.seed)
            loader = DataLoader(TensorDataset(torch.tensor(x), torch.tensor(y), torch.tensor(t)), batch_size=batch_size, shuffle=True)
            optimizer = torch.optim.Adam(self.model.parameters(), lr=1e-3, weight_decay=1e-4)
            pair_tensor = torch.tensor(pair_indices, dtype=torch.long) if pair_indices is not None and len(pair_indices) else None
            for epoch in range(epochs):
                total = 0.0
                pair_total = 0.0
                count = 0
                for bx, by, bt in loader:
                    optimizer.zero_grad()
                    logits = self.model(bx)
                    probabilities = torch.sigmoid(logits)
                    loss = F.binary_cross_entropy_with_logits(logits, by) + self.kd_lambda * F.mse_loss(probabilities, bt)
                    loss.backward()
                    optimizer.step()
                    total += float(loss.detach()) * len(bx)
                    count += len(bx)
                pair_count = 0
                if pair_tensor is not None and pairwise_lambda > 0:
                    order = torch.randperm(len(pair_tensor))
                    x_tensor = torch.tensor(x)
                    for start in range(0, len(order), batch_size):
                        batch_pairs = pair_tensor[order[start : start + batch_size]]
                        optimizer.zero_grad()
                        pos_logits = self.model(x_tensor[batch_pairs[:, 0]])
                        neg_logits = self.model(x_tensor[batch_pairs[:, 1]])
                        pair_loss = -F.logsigmoid(pos_logits - neg_logits).mean()
                        (pairwise_lambda * pair_loss).backward()
                        optimizer.step()
                        pair_total += float(pair_loss.detach()) * len(batch_pairs)
                        pair_count += len(batch_pairs)
                logs.append(
                    {
                        "epoch": epoch + 1,
                        "loss": total / max(1, count),
                        "pairwise_loss": pair_total / max(1, pair_count) if pair_count else 0.0,
                        "pairwise_lambda": float(pairwise_lambda),
                        "pair_count": int(len(pair_tensor)) if pair_tensor is not None else 0,
                        "backend": "torch_mlp",
                    }
                )
            return logs
        rng = np.random.default_rng(self.seed)
        self.weights = rng.normal(0, 0.02, size=x.shape[1]).astype(np.float32)
        lr = 0.08
        for epoch in range(max(8, epochs * 4)):
            logits = x @ self.weights + self.bias
            probabilities = 1.0 / (1.0 + np.exp(-np.clip(logits, -20, 20)))
            bce_grad = probabilities - y
            kd_grad = 2 * self.kd_lambda * (probabilities - t) * probabilities * (1 - probabilities)
            grad = bce_grad + kd_grad
            self.weights -= lr * ((x.T @ grad) / max(1, len(x)) + 1e-4 * self.weights)
            self.bias -= lr * float(grad.mean())
            bce = -(y * np.log(probabilities + 1e-8) + (1 - y) * np.log(1 - probabilities + 1e-8)).mean()
            logs.append(
                {
                    "epoch": epoch + 1,
                    "loss": float(bce + self.kd_lambda * np.mean((probabilities - t) ** 2)),
                    "pairwise_loss": 0.0,
                    "pairwise_lambda": float(pairwise_lambda),
                    "pair_count": int(len(pair_indices)) if pair_indices is not None else 0,
                    "backend": "numpy_linear",
                }
            )
        return logs

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        """Predict student reranker probabilities."""
        x = np.asarray(features, dtype=np.float32)
        if TORCH_AVAILABLE and self.model is not None:
            with torch.no_grad():
                return torch.sigmoid(self.model(torch.tensor(x))).numpy()
        logits = x @ self.weights + self.bias
        return 1.0 / (1.0 + np.exp(-np.clip(logits, -20, 20)))

    def save(self, path: str | Path) -> None:
        """Persist reranker parameters."""
        payload = {"kd_lambda": self.kd_lambda, "seed": self.seed, "weights": self.weights, "bias": self.bias, "backend": "torch" if TORCH_AVAILABLE and self.model else "numpy", "state_dict": self.model.state_dict() if TORCH_AVAILABLE and self.model else None}
        if payload["backend"] == "torch":
            torch.save(payload, path)
        else:
            dump_pickle(payload, path)

    @classmethod
    def load(cls, path: str | Path) -> "DistilledReranker":
        """Load a reranker artifact."""
        payload = torch.load(path, map_location="cpu") if TORCH_AVAILABLE else load_pickle(path)
        model = cls(payload.get("kd_lambda", 0.25), payload.get("seed", 2026))
        model.weights = payload.get("weights", model.weights)
        model.bias = payload.get("bias", 0.0)
        if payload.get("backend") == "torch" and TORCH_AVAILABLE and model.model is not None:
            model.model.load_state_dict(payload["state_dict"])
            model.model.eval()
        elif payload.get("backend") != "torch":
            model.model = None
        return model
