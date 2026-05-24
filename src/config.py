"""Configuration and project path helpers."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load project YAML configuration and attach resolved project root."""
    config_path = Path(path) if path else ROOT / "config.yaml"
    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    config["_root"] = ROOT
    return config


def mode_config(config: dict[str, Any], mode: str) -> dict[str, Any]:
    """Return a config copy with quick/full values merged as `run`."""
    if mode not in {"quick", "api_quick", "algorithm_full", "llm_teacher_subset", "full", "paper_subset", "sampled_full"}:
        raise ValueError(f"Unknown run mode: {mode}")
    merged = deepcopy(config)
    if mode in config:
        merged["run"] = deepcopy(config[mode])
    elif mode in {"algorithm_full", "llm_teacher_subset", "full"}:
        merged["run"] = deepcopy(config["full"])
    elif mode == "sampled_full":
        merged["run"] = deepcopy(config["paper_subset"])
    else:
        merged["run"] = deepcopy(config["quick"])
    merged["mode"] = mode
    return merged


def project_path(config: dict[str, Any], key: str) -> Path:
    """Resolve a path stored under `paths` relative to the repo root."""
    value = Path(config["paths"][key])
    return value if value.is_absolute() else Path(config["_root"]) / value
