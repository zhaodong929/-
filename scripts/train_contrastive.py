"""Train semantic-structure contrastive alignment artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config, project_path
from src.models.contrastive_align import align_from_artifacts


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="quick")
    return parser.parse_args()


def main() -> None:
    """Run alignment."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    result = align_from_artifacts(
        project_path(config, "artifacts_dir"),
        project_path(config, "reports_dir"),
        epochs=int(config["run"]["epochs"]),
        tau=float(config["models"]["contrastive_tau"]),
        seed=int(config["project"]["seed"]),
    )
    print(f"Aligned courses: {len(result['course_ids'])}")


if __name__ == "__main__":
    main()
