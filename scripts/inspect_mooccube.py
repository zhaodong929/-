"""Inspect the local MOOCCube layout and write a markdown report."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.data.inspect import build_inspection_report, locate_mooccube


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--raw-dir", default="", help="Optional explicit MOOCCube root.")
    parser.add_argument("--report", default="", help="Optional markdown report path.")
    return parser.parse_args()


def main() -> None:
    """Run discovery and inspection."""
    args = parse_args()
    config = load_config(args.config)
    raw_dir = Path(args.raw_dir) if args.raw_dir else locate_mooccube(config["paths"]["raw_search_roots"], ROOT)
    report = Path(args.report) if args.report else project_path(config, "reports_dir") / "data_inspection_report.md"
    print(f"Detected MOOCCube root: {raw_dir}")
    print("Files:")
    for path in sorted(item for item in raw_dir.rglob("*") if item.is_file()):
        print(f"- {path.relative_to(raw_dir)} ({path.stat().st_size} bytes, {path.suffix or '<none>'})")
    build_inspection_report(raw_dir, report)
    print(f"Report written: {report}")


if __name__ == "__main__":
    main()
