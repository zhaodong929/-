"""Task-aware DashScope model routing."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelRoute:
    """Resolved model route for one task."""

    task_type: str
    model_role: str
    model_name: str

    def to_dict(self) -> dict[str, str]:
        """Return JSON-serializable route data."""
        return {"task_type": self.task_type, "model_role": self.model_role, "model_name": self.model_name}


class ModelRouter:
    """Resolve cheap/strong model names from config, environment, and CLI overrides."""

    def __init__(self, config: dict, model_role: str | None = None, model_name: str | None = None) -> None:
        self.config = config
        self.override_role = model_role
        self.override_name = model_name
        llm = config.get("llm", {})
        self.strong_model = os.getenv(llm.get("strong_model_env", "DASHSCOPE_STRONG_MODEL")) or llm.get("strong_model", "qwen3.6-plus")
        self.cheap_model = os.getenv(llm.get("cheap_model_env", "DASHSCOPE_CHEAP_MODEL")) or llm.get("cheap_model", "qwen3.6-flash")

    def resolve(self, task_type: str, model_role: str | None = None, model_name: str | None = None) -> ModelRoute:
        """Resolve a task into role and actual DashScope model name."""
        routing = self.config.get("llm", {}).get("routing", {})
        rule = routing.get(task_type, {})
        role = model_role or self.override_role or rule.get("role") or "cheap"
        if role not in {"cheap", "strong"}:
            role = "cheap"
        default = rule.get("default_model") or (self.strong_model if role == "strong" else self.cheap_model)
        actual = model_name or self.override_name or (self.strong_model if role == "strong" else self.cheap_model) or default
        return ModelRoute(task_type=task_type, model_role=role, model_name=actual)
