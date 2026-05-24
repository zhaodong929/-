"""Course and profile semantic encoders with offline fallbacks."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Iterable

import numpy as np

from src.llm.budget import BudgetManager
from src.utils.io import append_jsonl, dump_json, dump_pickle, iter_jsonl, load_json, load_pickle
from src.utils.text import keyword_tokens


def l2_normalize(matrix: np.ndarray) -> np.ndarray:
    """Normalize embedding rows for cosine retrieval."""
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.maximum(norms, 1e-8)


class HashingKeywordEncoder:
    """Dependency-free hashing bag-of-keywords encoder."""

    def __init__(self, features: int = 384) -> None:
        self.features = features

    def transform(self, texts: list[str]) -> np.ndarray:
        """Hash extracted tokens into signed normalized vectors."""
        rows = np.zeros((len(texts), self.features), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in keyword_tokens(text):
                digest = hashlib.sha1(token.encode("utf-8")).digest()
                column = int.from_bytes(digest[:4], "little") % self.features
                rows[row, column] += 1.0 if digest[4] % 2 else -1.0
        return l2_normalize(rows)


class DashScopeEmbeddingClient:
    """Cached Aliyun DashScope text embedding client."""

    def __init__(
        self,
        cache_path: str | Path,
        model: str = "text-embedding-v4",
        provider: str = "aliyun_dashscope",
        batch_size: int = 16,
        budget: BudgetManager | None = None,
    ) -> None:
        self.cache_path = Path(cache_path)
        self.model = model
        self.provider = provider
        self.batch_size = max(1, int(batch_size))
        self.budget = budget
        self.api_key = next(
            (os.getenv(name) for name in ("DASHSCOPE_API_KEY", "ALIYUN_API_KEY", "ALIYUN_DASHSCOPE_API_KEY") if os.getenv(name)),
            "",
        )
        self.cache = {
            row["text_hash"]: row["embedding"]
            for row in iter_jsonl(self.cache_path)
            if row.get("model") == self.model and "text_hash" in row and "embedding" in row
        }

    @property
    def enabled(self) -> bool:
        """Whether the embedding API can be attempted."""
        return bool(self.api_key)

    def _hash(self, text: str) -> str:
        return hashlib.sha256(f"{self.provider}|{self.model}|{text}".encode("utf-8")).hexdigest()

    def embed(self, texts: list[str]) -> np.ndarray:
        """Embed texts via DashScope with JSONL cache."""
        if not self.enabled:
            raise RuntimeError("DASHSCOPE_API_KEY is not configured.")
        for text in texts:
            if self._hash(text) in self.cache and self.budget:
                self.budget.record_embedding_call(cache_hit=True)
        pending = [(self._hash(text), text) for text in texts if self._hash(text) not in self.cache]
        for start in range(0, len(pending), self.batch_size):
            batch = pending[start : start + self.batch_size]
            if not batch:
                continue
            if self.budget and not self.budget.can_call_embedding():
                self.budget.write_report("reports/api_usage_summary.md")
                raise RuntimeError("Embedding budget exhausted.")
            embeddings = self._call_api([text for _, text in batch])
            if self.budget:
                self.budget.record_embedding_call(cache_hit=False)
            append_jsonl(
                [
                    {"text_hash": key, "provider": self.provider, "model": self.model, "embedding": vector}
                    for (key, _), vector in zip(batch, embeddings)
                ],
                self.cache_path,
            )
            for (key, _), vector in zip(batch, embeddings):
                self.cache[key] = vector
        return np.asarray([self.cache[self._hash(text)] for text in texts], dtype=np.float32)

    def _call_api(self, texts: list[str]) -> list[list[float]]:
        """Call DashScope TextEmbedding and normalize common response shapes."""
        try:
            import dashscope
            from http import HTTPStatus

            dashscope.api_key = self.api_key
            response = dashscope.TextEmbedding.call(model=self.model, input=texts if len(texts) > 1 else texts[0])
            status = getattr(response, "status_code", None) or response.get("status_code")
            if status != HTTPStatus.OK:
                raise RuntimeError(f"DashScope embedding status: {status}")
            output = getattr(response, "output", None) or response.get("output", {})
        except Exception as exc:
            raise RuntimeError(f"DashScope embedding call failed: {exc}") from exc
        raw = output.get("embeddings", []) if isinstance(output, dict) else []
        ordered: list[list[float] | None] = [None] * len(texts)
        for index, item in enumerate(raw):
            text_index = int(item.get("text_index", index))
            ordered[text_index] = item.get("embedding")
        vectors = [value for value in ordered if value is not None]
        if len(vectors) != len(texts):
            raise RuntimeError("DashScope embedding response length mismatch.")
        return vectors


class SemanticEncoder:
    """Select DashScope embeddings, sentence-transformers, TF-IDF, or hashing."""

    def __init__(
        self,
        features: int = 384,
        model_name: str = "BAAI/bge-small-zh-v1.5",
        embedding_model: str = "text-embedding-v4",
        embedding_provider: str = "aliyun_dashscope",
        embedding_cache_path: str | Path = "data/interim/embedding_cache.jsonl",
        embedding_batch_size: int = 16,
        allow_fallback: bool = True,
        budget: BudgetManager | None = None,
    ) -> None:
        self.features = features
        self.model_name = model_name
        self.embedding_model = embedding_model
        self.embedding_provider = embedding_provider
        self.embedding_cache_path = str(embedding_cache_path)
        self.embedding_batch_size = embedding_batch_size
        self.allow_fallback = allow_fallback
        self.budget = budget
        self.backend = "hashing_keywords"
        self.model = HashingKeywordEncoder(features)
        self.api_client = DashScopeEmbeddingClient(
            self.embedding_cache_path,
            self.embedding_model,
            self.embedding_provider,
            self.embedding_batch_size,
            self.budget,
        )

    def fit_transform(self, texts: list[str]) -> np.ndarray:
        """Fit a text backend when required and return course vectors."""
        api_error: Exception | None = None
        try:
            values = self.api_client.embed(texts)
            self.backend = f"{self.embedding_provider}:{self.embedding_model}"
            self.features = int(values.shape[1])
            self.model = None
            return l2_normalize(values)
        except Exception as exc:
            api_error = exc
            if not self.allow_fallback:
                raise RuntimeError(f"Required embedding backend `{self.embedding_model}` is unavailable: {exc}") from exc
        try:
            from sentence_transformers import SentenceTransformer

            transformer = SentenceTransformer(self.model_name, local_files_only=True)
            values = transformer.encode(texts, show_progress_bar=True, normalize_embeddings=True)
            self.backend = f"sentence_transformers:{self.model_name}"
            self.model = transformer
            self.features = int(np.asarray(values).shape[1])
            return np.asarray(values, dtype=np.float32)
        except Exception:
            pass
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer

            vectorizer = TfidfVectorizer(max_features=self.features, tokenizer=keyword_tokens, token_pattern=None)
            values = vectorizer.fit_transform(texts).toarray().astype(np.float32)
            self.backend = "tfidf"
            self.model = vectorizer
            self.features = int(values.shape[1])
            return l2_normalize(values)
        except Exception:
            self.backend = "hashing_keywords"
            self.model = HashingKeywordEncoder(self.features)
            return self.model.transform(texts)

    def transform(self, texts: list[str]) -> np.ndarray:
        """Encode new profile/query text with the fitted backend."""
        if self.backend == f"{self.embedding_provider}:{self.embedding_model}":
            try:
                return l2_normalize(self.api_client.embed(texts))
            except Exception as exc:
                if not self.allow_fallback:
                    raise RuntimeError(f"Required embedding backend `{self.embedding_model}` failed during transform: {exc}") from exc
                return np.zeros((len(texts), self.features), dtype=np.float32)
        if self.backend.startswith("sentence_transformers"):
            return np.asarray(self.model.encode(texts, normalize_embeddings=True), dtype=np.float32)
        if self.backend == "tfidf":
            return l2_normalize(self.model.transform(texts).toarray().astype(np.float32))
        return self.model.transform(texts)

    def save(self, artifact_dir: str | Path) -> None:
        """Persist backend metadata and fitted lightweight models."""
        target = Path(artifact_dir)
        target.mkdir(parents=True, exist_ok=True)
        dump_json(
            {
                "backend": self.backend,
                "features": self.features,
                "model_name": self.model_name,
                "embedding_provider": self.embedding_provider,
                "embedding_model": self.embedding_model,
                "embedding_cache_path": self.embedding_cache_path,
                "embedding_batch_size": self.embedding_batch_size,
                "allow_fallback": self.allow_fallback,
            },
            target / "embedding_backend.json",
        )
        if self.backend == "tfidf":
            dump_pickle(self.model, target / "semantic_encoder.pkl")

    @classmethod
    def load(cls, artifact_dir: str | Path) -> "SemanticEncoder":
        """Restore query encoder for semantic recall."""
        target = Path(artifact_dir)
        meta = load_json(target / "embedding_backend.json", {"backend": "hashing_keywords", "features": 384})
        encoder = cls(
            int(meta.get("features", 384)),
            meta.get("model_name", "BAAI/bge-small-zh-v1.5"),
            meta.get("embedding_model", "text-embedding-v4"),
            meta.get("embedding_provider", "aliyun_dashscope"),
            meta.get("embedding_cache_path", "data/interim/embedding_cache.jsonl"),
            int(meta.get("embedding_batch_size", 16)),
            bool(meta.get("allow_fallback", True)),
        )
        encoder.backend = meta["backend"]
        if encoder.backend == f"{encoder.embedding_provider}:{encoder.embedding_model}":
            encoder.model = None
        if encoder.backend == "tfidf":
            encoder.model = load_pickle(target / "semantic_encoder.pkl")
        elif encoder.backend.startswith("sentence_transformers"):
            try:
                from sentence_transformers import SentenceTransformer

                encoder.model = SentenceTransformer(encoder.model_name, local_files_only=True)
            except Exception:
                encoder.backend = "hashing_keywords"
                encoder.model = HashingKeywordEncoder(encoder.features)
        return encoder
