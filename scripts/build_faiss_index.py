"""Build or rebuild the semantic course vector index."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.embeddings.vector_index import VectorIndex
from src.utils.io import load_json


def parse_args() -> argparse.Namespace:
    """Parse CLI options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    return parser.parse_args()


def main() -> None:
    """Load exported vectors and write the best available index."""
    config = load_config(parse_args().config)
    artifacts = project_path(config, "artifacts_dir")
    vectors = np.load(artifacts / "course_embeddings.npy")
    ids = load_json(artifacts / "course_id_map.json")["course_ids"]
    index = VectorIndex(ids, vectors).build()
    index.save(artifacts / "semantic_index.pkl")
    print(f"Index backend: {index.backend}")


if __name__ == "__main__":
    main()
