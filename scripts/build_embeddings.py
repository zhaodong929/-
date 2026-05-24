"""Build course text embeddings and semantic query artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.llm.budget import BudgetManager
from src.embeddings.encoder import SemanticEncoder
from src.embeddings.vector_index import VectorIndex
from src.reporting.api_usage import write_api_usage_summary
from src.utils.io import dump_json, ensure_dir, read_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--budget-embedding-calls", type=int, default=0)
    return parser.parse_args()


def build_embeddings(config: dict, budget: BudgetManager | None = None) -> np.ndarray:
    """Build semantic vectors with backend fallback."""
    processed = project_path(config, "processed_dir")
    artifacts = ensure_dir(project_path(config, "artifacts_dir"))
    texts = read_frame(processed / "course_texts.csv")
    encoder = SemanticEncoder(
        int(config["run"]["embedding_features"]),
        embedding_model=config["embedding"]["model"],
        embedding_provider=config["embedding"]["provider"],
        embedding_cache_path=project_path(config, "embedding_cache"),
        embedding_batch_size=int(config["embedding"].get("batch_size", 16)),
        allow_fallback=config.get("mode") != "full",
        budget=budget,
    )
    vectors = encoder.fit_transform(texts["course_text"].astype(str).tolist())
    np.save(artifacts / "course_embeddings.npy", vectors)
    ids = texts["course_id"].astype(str).tolist()
    dump_json({"course_ids": ids}, artifacts / "course_id_map.json")
    encoder.save(artifacts)
    VectorIndex(ids, vectors).build().save(artifacts / "semantic_index.pkl")
    return vectors


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    budget = BudgetManager(max_embedding_calls=args.budget_embedding_calls or int(config.get("api_budget", {}).get("default_max_embedding_calls", 1000)))
    vectors = build_embeddings(config, budget)
    budget.write_report(project_path(config, "reports_dir") / "api_usage_budget_last.md", args.mode)
    write_api_usage_summary(config, args.mode)
    print(f"Built course embeddings: {vectors.shape}")


if __name__ == "__main__":
    main()
