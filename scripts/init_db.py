"""Initialize SQLite demo database from processed tables."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.service.database import init_database


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    return parser.parse_args()


def main() -> None:
    """Initialize DB."""
    config = load_config(parse_args().config)
    init_database(project_path(config, "database"), project_path(config, "processed_dir"))
    print(f"Database initialized: {project_path(config, 'database')}")


if __name__ == "__main__":
    main()
