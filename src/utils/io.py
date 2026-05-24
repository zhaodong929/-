"""Small IO helpers used by scripts and modules."""

from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


def ensure_dir(path: str | Path) -> Path:
    """Create and return a directory path."""
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def ensure_parent(path: str | Path) -> Path:
    """Create a file parent directory and return the file path."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path


def write_frame(frame: pd.DataFrame, path: str | Path) -> None:
    """Write a UTF-8 CSV with stable empty handling."""
    frame.to_csv(ensure_parent(path), index=False, encoding="utf-8")


def read_frame(path: str | Path, columns: list[str] | None = None) -> pd.DataFrame:
    """Read a CSV or return an empty frame when it has not been built yet."""
    file_path = Path(path)
    if not file_path.exists():
        return pd.DataFrame(columns=columns or [])
    return pd.read_csv(file_path, dtype=str, keep_default_na=False)


def dump_json(data: Any, path: str | Path) -> None:
    """Write JSON with readable Unicode."""
    with ensure_parent(path).open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def load_json(path: str | Path, default: Any = None) -> Any:
    """Load JSON with a default for absent artifacts."""
    file_path = Path(path)
    if not file_path.exists():
        return default
    with file_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def append_jsonl(records: Iterable[dict[str, Any]], path: str | Path) -> None:
    """Append records to a JSONL file."""
    with ensure_parent(path).open("a", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def iter_jsonl(path: str | Path) -> Iterable[dict[str, Any]]:
    """Yield valid JSONL records and skip malformed blank lines."""
    file_path = Path(path)
    if not file_path.exists():
        return
    with file_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                yield value


def dump_pickle(data: Any, path: str | Path) -> None:
    """Persist a pickle artifact."""
    with ensure_parent(path).open("wb") as handle:
        pickle.dump(data, handle)


def load_pickle(path: str | Path, default: Any = None) -> Any:
    """Load a pickle artifact."""
    file_path = Path(path)
    if not file_path.exists():
        return default
    with file_path.open("rb") as handle:
        return pickle.load(handle)
