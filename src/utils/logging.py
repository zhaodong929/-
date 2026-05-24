"""Markdown report logger for preprocessing fallbacks."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.utils.io import ensure_parent


class MarkdownLog:
    """Append dated bullet entries to a markdown report."""

    def __init__(self, path: str | Path, title: str) -> None:
        self.path = ensure_parent(path)
        if not self.path.exists():
            self.path.write_text(f"# {title}\n\n", encoding="utf-8")

    def note(self, message: str) -> None:
        """Append one preprocessing or fallback note."""
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(f"- `{stamp}` {message}\n")
