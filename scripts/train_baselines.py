"""Train and evaluate Popularity, ItemCF, and BPR-MF baselines."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.evaluation.diversity import categorical_vectors
from src.evaluation.evaluator import evaluate_ranker
from src.models.bpr_mf import BPRMFRecommender
from src.models.itemcf import ItemCFRecommender
from src.models.popularity import PopularityRecommender
from src.utils.io import dump_pickle, ensure_dir, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse command options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--skip-bpr", action="store_true")
    return parser.parse_args()


def train_and_evaluate(config: dict, skip_bpr: bool = False):
    """Train baselines and write the baseline report CSV."""
    processed = project_path(config, "processed_dir")
    artifacts = ensure_dir(project_path(config, "artifacts_dir"))
    reports = ensure_dir(project_path(config, "reports_dir"))
    train = read_frame(processed / "train.csv")
    test = read_frame(processed / "test.csv")
    courses = read_frame(processed / "courses.csv")
    course_ids = courses["course_id"].astype(str).tolist()
    vectors = categorical_vectors(dict(zip(courses["course_id"].astype(str), courses["category"].astype(str))))
    popularity = PopularityRecommender().fit(train, course_ids)
    itemcf = ItemCFRecommender("cosine").fit(train, course_ids)
    dump_pickle(popularity, artifacts / "popularity.pkl")
    dump_pickle(itemcf, artifacts / "itemcf.pkl")
    frames = [
        evaluate_ranker("Popularity", popularity.recommend, test, set(course_ids), config["evaluation"]["ks"], vectors),
        evaluate_ranker("ItemCF", itemcf.recommend, test, set(course_ids), config["evaluation"]["ks"], vectors),
    ]
    if not skip_bpr:
        bpr = BPRMFRecommender(int(config["models"]["embedding_dim"]), int(config["project"]["seed"]))
        bpr.fit(
            train,
            course_ids,
            epochs=int(config["run"]["epochs"]),
            batch_size=int(config["models"]["batch_size"]),
            lr=float(config["models"]["learning_rate"]),
            weight_decay=float(config["models"]["weight_decay"]),
        )
        bpr.save(artifacts / "bpr_mf.pt")
        frames.append(evaluate_ranker("BPR-MF", bpr.recommend, test, set(course_ids), config["evaluation"]["ks"], vectors))
    results = __import__("pandas").concat(frames, ignore_index=True)
    write_frame(results, reports / "baseline_results.csv")
    return results


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    print(train_and_evaluate(config, args.skip_bpr).to_string(index=False))


if __name__ == "__main__":
    main()
