"""Build course knowledge graph artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.kg.kg_builder import build_kg


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    return parser.parse_args()


def main() -> None:
    """Build graph and print size."""
    config = load_config(parse_args().config)
    edges = build_kg(project_path(config, "processed_dir"), project_path(config, "artifacts_dir"), project_path(config, "reports_dir"))
    print(f"KG edges: {len(edges)}")


if __name__ == "__main__":
    main()
