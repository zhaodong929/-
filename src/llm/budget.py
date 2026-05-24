"""Budget accounting for cost-aware API experiments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import time


@dataclass
class BudgetManager:
    """Track API call budgets and write usage reports."""

    max_llm_calls: int = 100
    max_embedding_calls: int = 1000
    max_teacher_calls: int = 100
    max_runtime_minutes: int = 60
    max_input_tokens: int | None = None
    max_output_tokens: int | None = None
    current_llm_calls: int = 0
    current_embedding_calls: int = 0
    current_teacher_calls: int = 0
    cheap_model_calls: int = 0
    strong_model_calls: int = 0
    embedding_calls: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    fallback_count: int = 0
    start_time: float = field(default_factory=time.time)
    stop_reason: str = ""
    graceful_stopped: bool = False
    explanation_calls: int = 0

    def _elapsed_minutes(self) -> float:
        return (time.time() - self.start_time) / 60.0

    def should_stop(self) -> bool:
        """Return whether runtime budget is exhausted."""
        if self.stop_reason:
            return True
        if self.max_runtime_minutes and self._elapsed_minutes() >= self.max_runtime_minutes:
            self.stop_reason = "runtime_budget_exceeded"
            self.graceful_stopped = True
        return bool(self.stop_reason)

    def can_call_llm(self, task_type: str, model_role: str) -> bool:
        """Check LLM budget before one remote call."""
        if self.should_stop():
            return False
        if self.current_llm_calls >= self.max_llm_calls:
            self.stop_reason = "llm_call_budget_exceeded"
            self.graceful_stopped = True
            return False
        if task_type == "teacher_scorer" and self.current_teacher_calls >= self.max_teacher_calls:
            self.stop_reason = "teacher_call_budget_exceeded"
            self.graceful_stopped = True
            return False
        return True

    def can_call_embedding(self) -> bool:
        """Check embedding budget before one remote call."""
        if self.should_stop():
            return False
        if self.current_embedding_calls >= self.max_embedding_calls:
            self.stop_reason = "embedding_call_budget_exceeded"
            self.graceful_stopped = True
            return False
        return True

    def record_llm_call(self, task_type: str, model_role: str, model_name: str, cache_hit: bool = False) -> None:
        """Record one LLM call or cache hit."""
        if cache_hit:
            self.cache_hits += 1
            return
        self.cache_misses += 1
        self.current_llm_calls += 1
        if task_type == "teacher_scorer":
            self.current_teacher_calls += 1
        if task_type == "explanation":
            self.explanation_calls += 1
        if model_role == "strong":
            self.strong_model_calls += 1
        else:
            self.cheap_model_calls += 1

    def record_embedding_call(self, cache_hit: bool = False) -> None:
        """Record one embedding call or cache hit."""
        if cache_hit:
            self.cache_hits += 1
            return
        self.cache_misses += 1
        self.current_embedding_calls += 1
        self.embedding_calls += 1

    def record_fallback(self, reason: str) -> None:
        """Record fallback use and preserve first reason."""
        self.fallback_count += 1
        if not self.stop_reason:
            self.stop_reason = reason

    def to_dict(self) -> dict:
        """Return JSON-compatible budget state."""
        return {
            "max_llm_calls": self.max_llm_calls,
            "max_embedding_calls": self.max_embedding_calls,
            "max_teacher_calls": self.max_teacher_calls,
            "max_runtime_minutes": self.max_runtime_minutes,
            "current_llm_calls": self.current_llm_calls,
            "current_embedding_calls": self.current_embedding_calls,
            "current_teacher_calls": self.current_teacher_calls,
            "cheap_model_calls": self.cheap_model_calls,
            "strong_model_calls": self.strong_model_calls,
            "embedding_calls": self.embedding_calls,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "fallback_count": self.fallback_count,
            "stop_reason": self.stop_reason,
            "graceful_stopped": self.graceful_stopped,
            "runtime_minutes": round(self._elapsed_minutes(), 3),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def write_report(self, path: str | Path = "reports/api_usage_summary.md", mode: str = "unknown", extra: dict | None = None) -> None:
        """Write a human-readable API usage summary."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        values = self.to_dict()
        extra = extra or {}
        lines = [
            "# API Usage Summary",
            "",
            f"- mode: `{mode}`",
            f"- embedding 调用次数: `{values['embedding_calls']}`",
            f"- embedding cache hit: `{extra.get('embedding_cache_hit', 0)}`",
            f"- embedding cache miss: `{values['current_embedding_calls']}`",
            f"- LLM 调用次数: `{values['current_llm_calls']}`",
            f"- cheap_model 调用次数: `{values['cheap_model_calls']}`",
            f"- strong_model 调用次数: `{values['strong_model_calls']}`",
            f"- teacher scoring 调用次数: `{values['current_teacher_calls']}`",
            f"- remote teacher scoring 数量: `{extra.get('remote_teacher_samples', 0)}`",
            f"- heuristic teacher scoring 数量: `{extra.get('heuristic_teacher_samples', 0)}`",
            f"- explanation 调用次数: `{self.explanation_calls}`",
            f"- fallback 次数: `{values['fallback_count']}`",
            f"- 总运行时长: `{values['runtime_minutes']}` minutes",
            f"- stop_reason: `{values['stop_reason']}`",
            f"- graceful_stopped: `{values['graceful_stopped']}`",
            f"- 是否完成 api_quick: `{mode == 'api_quick' and not values['graceful_stopped']}`",
            f"- 是否完成 algorithm_full: `{mode == 'algorithm_full' and not values['graceful_stopped']}`",
            f"- 是否完成 llm_teacher_subset: `{mode == 'llm_teacher_subset' and not values['graceful_stopped']}`",
            f"- 是否完成 full: `{mode == 'full' and not values['graceful_stopped']}`",
            "",
        ]
        if mode == "api_quick":
            lines.append("本结果仅用于 API smoke test，不作为论文最终实验。")
        elif mode == "algorithm_full":
            lines.append("本实验使用全量数据训练推荐模型，但 LLM teacher 使用 hybrid 策略。")
        elif mode == "llm_teacher_subset":
            lines.append("本实验用于验证 qwen3.6-plus teacher distillation 的边际效果。")
        elif mode == "full":
            lines.append("本实验为论文最终候选结果，需结合 manifest、消融、冷启动和 API 统计共同检查。")
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
