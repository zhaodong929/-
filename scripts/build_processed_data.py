"""Build normalized CSV data and recommendation splits."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.data.mooccube_loader import MOOCCubeLoader
from src.data.preprocess import normalize_processed_data


def parse_args() -> argparse.Namespace:
    """Parse command arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    parser.add_argument("--raw-dir", default="")
    parser.add_argument("--sample-frac", type=float, default=None)
    parser.add_argument("--sample-max-users", type=int, default=None)
    parser.add_argument("--sample-seed", type=int, default=None)
    parser.add_argument("--sample-strategy", default=None)
    parser.add_argument("--preserve-cache", action="store_true", help="Accepted for pipeline compatibility; raw/API caches are not modified by preprocessing.")
    return parser.parse_args()


def main() -> None:
    """Run data normalization."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    if args.sample_frac is not None:
        config["run"]["sample_frac"] = args.sample_frac
    if args.sample_max_users is not None:
        config["run"]["sample_max_users"] = args.sample_max_users
    if args.sample_seed is not None:
        config["run"]["sample_seed"] = args.sample_seed
    if args.sample_strategy:
        config["run"]["sample_strategy"] = args.sample_strategy
    loader = MOOCCubeLoader(args.raw_dir or None, config["paths"]["raw_search_roots"], ROOT)
    tables = normalize_processed_data(
        loader,
        project_path(config, "processed_dir"),
        project_path(config, "reports_dir") / "preprocess_log.md",
        args.mode,
        int(config["project"]["seed"]),
        config["run"],
    )
    print(f"Raw data root: {loader.raw_dir}")
    for name, frame in tables.items():
        print(f"{name}: {len(frame)} rows")


if __name__ == "__main__":
    main()
