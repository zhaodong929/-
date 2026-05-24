"""Generate global API usage summary from persistent caches and logs."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, mode_config
from src.reporting.api_usage import write_api_usage_summary


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--mode", choices=["quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"], default="paper_subset")
    return parser.parse_args()


def main() -> None:
    """CLI entrypoint."""
    args = parse_args()
    summary = write_api_usage_summary(mode_config(load_config(args.config), args.mode), args.mode)
    print(
        "API usage summary:",
        f"remote_llm_calls={summary['remote_llm_calls']}",
        f"cheap_remote={summary['cheap_model_remote_calls']}",
        f"cheap_cache_hits={summary['cheap_model_cache_hits']}",
        f"strong_remote={summary['strong_model_remote_calls']}",
        f"strong_cache_hits={summary['strong_model_cache_hits']}",
    )


if __name__ == "__main__":
    main()
