"""Train LightGCN and export graph embeddings."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.evaluation.diversity import categorical_vectors
from src.evaluation.evaluator import evaluate_ranker
from src.models.lightgcn import LightGCNRecommender
from src.utils.io import ensure_dir, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse command options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    return parser.parse_args()


def train_lightgcn(config: dict) -> LightGCNRecommender:
    """Train and persist a LightGCN model."""
    processed = project_path(config, "processed_dir")
    artifacts = ensure_dir(project_path(config, "artifacts_dir"))
    reports = ensure_dir(project_path(config, "reports_dir"))
    train = read_frame(processed / "train.csv")
    test = read_frame(processed / "test.csv")
    courses = read_frame(processed / "courses.csv")
    ids = courses["course_id"].astype(str).tolist()
    model = LightGCNRecommender(
        int(config["models"]["embedding_dim"]),
        int(config["models"]["lightgcn_layers"]),
        int(config["project"]["seed"]),
    )
    log = model.fit(
        train,
        ids,
        epochs=int(config["run"]["epochs"]),
        batch_size=int(config["models"]["batch_size"]),
        lr=float(config["models"]["learning_rate"]),
    )
    model.save(artifacts)
    write_frame(__import__("pandas").DataFrame(log), reports / "lightgcn_training_log.csv")
    vectors = categorical_vectors(dict(zip(courses["course_id"].astype(str), courses["category"].astype(str))))
    evaluation = evaluate_ranker("LightGCN", model.recommend, test, set(ids), config["evaluation"]["ks"], vectors)
    write_frame(evaluation, reports / "lightgcn_results.csv")
    return model


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    model = train_lightgcn(config)
    print(f"LightGCN embeddings exported for {len(model.user_ids)} users and {len(model.item_ids)} courses.")


if __name__ == "__main__":
    main()
