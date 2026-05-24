"""Train distilled ranking model from positives and sampled negatives."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.data.negative_sampling import NegativeSampler
from src.llm.teacher_scorer import heuristic_teacher, load_teacher_score_records
from src.models.reranker import DistilledReranker, FEATURE_NAMES, FeatureBuilder
from src.utils.io import ensure_dir, read_frame, write_frame


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--teacher-policy", choices=["remote_only", "heuristic_only", "hybrid"], default="hybrid")
    parser.add_argument("--reranker-fusion", choices=["none", "validate"], default="none")
    parser.add_argument("--base-score", choices=["lightgcn_semantic", "lightgcn_semantic_kg"], default="lightgcn_semantic_kg")
    parser.add_argument("--pairwise-lambda", type=float, default=0.2, help="Weight for same-user positive-over-negative pairwise ranking loss.")
    parser.add_argument("--pairwise-negatives-per-positive", type=int, default=3)
    return parser.parse_args()


def build_labeled_candidates(config: dict) -> pd.DataFrame:
    """Build deterministic positive and negative reranker training candidates."""
    processed = project_path(config, "processed_dir")
    train = read_frame(processed / "train.csv")
    valid = read_frame(processed / "valid.csv")
    test = read_frame(processed / "test.csv")
    courses = read_frame(processed / "courses.csv")
    all_positive = pd.concat([train, valid, test], ignore_index=True)
    sampler = NegativeSampler(train, courses["course_id"].astype(str), int(config["project"]["seed"]), all_positive=all_positive)
    positives = train[["student_id", "course_id"]].copy()
    positives["label"] = 1
    negatives = sampler.training_negatives(positives, int(config["models"]["negative_per_positive"]))
    return pd.concat([positives, negatives], ignore_index=True)


def _build_pair_indices(sample_users: list[str], labels: list[float], negatives_per_positive: int = 3) -> np.ndarray:
    """Construct same-user positive-over-negative training pairs."""
    grouped: dict[str, dict[str, list[int]]] = {}
    for index, (user_id, label) in enumerate(zip(sample_users, labels)):
        bucket = grouped.setdefault(str(user_id), {"pos": [], "neg": []})
        bucket["pos" if float(label) > 0.5 else "neg"].append(index)
    pairs: list[tuple[int, int]] = []
    for bucket in grouped.values():
        if not bucket["pos"] or not bucket["neg"]:
            continue
        negs = bucket["neg"][: max(1, negatives_per_positive)]
        for pos_index in bucket["pos"]:
            for neg_index in negs:
                pairs.append((pos_index, neg_index))
    return np.asarray(pairs, dtype=np.int64)


def train_reranker(
    config: dict,
    teacher_policy: str = "hybrid",
    pairwise_lambda: float = 0.2,
    pairwise_negatives_per_positive: int = 3,
) -> DistilledReranker:
    """Build feature labels and train reranker."""
    processed = project_path(config, "processed_dir")
    artifacts = ensure_dir(project_path(config, "artifacts_dir"))
    reports = ensure_dir(project_path(config, "reports_dir"))
    valid = read_frame(processed / "valid.csv")
    labeled = build_labeled_candidates(config)
    write_frame(labeled, project_path(config, "interim_dir") / "reranker_train_candidates.csv")
    builder = FeatureBuilder(processed, artifacts)
    teacher_lookup = load_teacher_score_records(project_path(config, "interim_dir") / "teacher_scores.jsonl")
    features, labels, teachers, sample_users = [], [], [], []
    remote_teacher_samples = 0
    heuristic_teacher_samples = 0
    target_excluded = True
    for row in tqdm(labeled.itertuples(index=False), total=len(labeled), desc="reranker features", leave=False):
        history_override = None
        if int(row.label) == 1:
            history_override = [item for item in builder.history.get(str(row.student_id), []) if item != str(row.course_id)]
        base = builder.feature_dict(str(row.student_id), str(row.course_id), history_override=history_override)
        remote = teacher_lookup.get((str(row.student_id), str(row.course_id)))
        if teacher_policy == "remote_only" and remote is None:
            continue
        if teacher_policy == "heuristic_only" or remote is None:
            teacher = heuristic_teacher(base)
            heuristic_teacher_samples += 1
        else:
            teacher = remote[0]
            remote_teacher_samples += 1
        # Teacher supervision is the KD target; default inference does not use teacher_score as an input feature.
        features.append([base[name] for name in FEATURE_NAMES])
        labels.append(float(row.label))
        teachers.append(float(teacher))
        sample_users.append(str(row.student_id))
    model = DistilledReranker(float(config["models"]["kd_lambda"]), int(config["project"]["seed"]))
    if not labels:
        print("Warning: no reranker samples after teacher_policy filtering; falling back to heuristic_only.")
        return train_reranker(config, "heuristic_only", pairwise_lambda, pairwise_negatives_per_positive)
    pair_indices = _build_pair_indices(sample_users, labels, pairwise_negatives_per_positive)
    logs = model.fit(
        np.asarray(features),
        np.asarray(labels),
        np.asarray(teachers),
        int(config["run"]["epochs"]),
        int(config["models"]["batch_size"]),
        pair_indices=pair_indices,
        pairwise_lambda=pairwise_lambda,
    )
    model.save(artifacts / "reranker.pt")
    log_frame = pd.DataFrame(logs)
    log_frame["target_excluded"] = target_excluded
    log_frame["teacher_policy"] = teacher_policy
    log_frame["remote_teacher_samples"] = remote_teacher_samples
    log_frame["heuristic_teacher_samples"] = heuristic_teacher_samples
    log_frame["remote_teacher_coverage"] = remote_teacher_samples / max(1, remote_teacher_samples + heuristic_teacher_samples)
    log_frame["lambda_kd"] = float(config["models"]["kd_lambda"])
    log_frame["feature_names"] = "|".join(FEATURE_NAMES)
    log_frame["train_samples"] = len(labels)
    log_frame["valid_samples"] = len(valid)
    log_frame["pairwise_lambda"] = float(pairwise_lambda)
    log_frame["pair_count"] = int(len(pair_indices))
    if not log_frame.empty:
        log_frame["final_loss"] = float(log_frame["loss"].iloc[-1])
    write_frame(log_frame, reports / "reranker_training_log.csv")
    warning_path = reports / "teacher_overlap_warning.md"
    if remote_teacher_samples < 1000 and teacher_policy in {"hybrid", "remote_only"}:
        warning_path.write_text(
            f"# Teacher Coverage Warning\n\n- remote_teacher_samples: `{remote_teacher_samples}`\n- target_minimum: `1000`\n- 当前 remote teacher 与 reranker 训练样本重叠不足，蒸馏收益可能不稳定。\n",
            encoding="utf-8",
        )
    elif warning_path.exists():
        warning_path.unlink()
    (reports / "reranker_fix_log.md").write_text(
        "# Reranker Fix Log\n\n- target_excluded=True\n- Positive training features exclude the target course from user history.\n- Negative samples keep the user's training history unchanged.\n",
        encoding="utf-8",
    )
    return model


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    model = train_reranker(
        mode_config(load_config(args.config), args.mode),
        args.teacher_policy,
        args.pairwise_lambda,
        args.pairwise_negatives_per_positive,
    )
    print(f"Reranker feature count: {len(FEATURE_NAMES)}; backend model: {type(model.model).__name__ if model.model else 'numpy'}")


if __name__ == "__main__":
    main()
