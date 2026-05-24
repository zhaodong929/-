"""Generate recommendation process case studies."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config
from src.reporting.case_study import generate_case_studies


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="full")
    parser.add_argument("--num-cases", type=int, default=5)
    return parser.parse_args()


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    config = mode_config(load_config(args.config), args.mode)
    paths = generate_case_studies(config, args.num_cases)
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
