"""Cached optional DashScope-compatible LLM client."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from src.llm.budget import BudgetManager
from src.utils.io import append_jsonl, iter_jsonl


class LLMClient:
    """Call Aliyun DashScope OpenAI-compatible chat models with cache."""

    def __init__(
        self,
        cache_path: str | Path,
        model: str = "qwen3.6-plus",
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        provider: str = "aliyun_dashscope",
        enable_thinking: bool = True,
        strict: bool = False,
        model_role: str = "strong",
        task_type: str = "general",
        budget: BudgetManager | None = None,
    ) -> None:
        self.cache_path = Path(cache_path)
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.provider = provider
        self.enable_thinking = enable_thinking
        self.strict = strict
        self.model_role = model_role
        self.task_type = task_type
        self.budget = budget
        self.api_key = next(
            (os.getenv(name) for name in ("DASHSCOPE_API_KEY", "ALIYUN_API_KEY", "ALIYUN_DASHSCOPE_API_KEY") if os.getenv(name)),
            "",
        )
        self.cache = {
            row["prompt_hash"]: {"response": row["response"], "remote": bool(row.get("remote", False))}
            for row in iter_jsonl(self.cache_path)
            if "prompt_hash" in row and "response" in row
        }

    @property
    def enabled(self) -> bool:
        """Whether a remote key and endpoint are configured."""
        return bool(self.api_key and self.base_url)

    def call_llm(
        self,
        prompt: str,
        fallback: str = "",
        task_type: str | None = None,
        model_role: str | None = None,
        model_name: str | None = None,
    ) -> str:
        """Call the remote chat completion endpoint once per unique prompt."""
        active_task = task_type or self.task_type
        active_role = model_role or self.model_role
        active_model = model_name or self.model
        key = hashlib.sha256(f"{self.provider}|{active_model}|{prompt}".encode("utf-8")).hexdigest()
        if key in self.cache and not (self.strict and not self.cache[key].get("remote", False)):
            if self.budget:
                self.budget.record_llm_call(active_task, active_role, active_model, cache_hit=True)
            append_jsonl(
                [
                    {
                        "prompt_hash": key,
                        "provider": self.provider,
                        "model_role": active_role,
                        "actual_model": active_model,
                        "task_type": active_task,
                        "cache_hit": True,
                        "fallback_used": False,
                    }
                ],
                self.cache_path.with_name("api_call_log.jsonl"),
            )
            return str(self.cache[key]["response"])
        response = fallback
        remote_error: Exception | None = None
        remote_success = False
        if self.budget and not self.budget.can_call_llm(active_task, active_role):
            self.budget.write_report("reports/api_usage_summary.md", extra={"stop_reason": self.budget.stop_reason})
            return fallback
        if self.enabled:
            try:
                from openai import OpenAI

                client = OpenAI(api_key=self.api_key, base_url=self.base_url)
                completion = client.chat.completions.create(
                    model=active_model,
                    messages=[{"role": "user", "content": prompt}],
                    extra_body={"enable_thinking": self.enable_thinking},
                    stream=True,
                )
                content: list[str] = []
                reasoning: list[str] = []
                for chunk in completion:
                    choices = getattr(chunk, "choices", None) or []
                    if not choices:
                        continue
                    delta = choices[0].delta
                    if hasattr(delta, "reasoning_content") and delta.reasoning_content is not None:
                        reasoning.append(delta.reasoning_content)
                    if hasattr(delta, "content") and delta.content:
                        content.append(delta.content)
                generated = "".join(content).strip()
                if generated:
                    response = generated
                    remote_success = True
            except Exception as exc:
                remote_error = exc
                try:
                    import requests

                    result = requests.post(
                        f"{self.base_url}/chat/completions",
                        json={
                            "model": active_model,
                            "messages": [{"role": "user", "content": prompt}],
                            "extra_body": {"enable_thinking": self.enable_thinking},
                            "stream": False,
                        },
                        headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                        timeout=60,
                    )
                    result.raise_for_status()
                    response = result.json()["choices"][0]["message"]["content"]
                    remote_success = bool(str(response).strip())
                except Exception as fallback_exc:
                    remote_error = fallback_exc
                    response = fallback
        elif self.strict:
            raise RuntimeError(f"Required LLM backend `{self.model}` is unavailable: API key or base_url is missing.")
        if self.strict and remote_error is not None:
            raise RuntimeError(f"Required LLM backend `{self.model}` failed: {remote_error}") from remote_error
        if self.strict and self.enabled and not remote_success:
            raise RuntimeError(f"Required LLM backend `{self.model}` returned an empty response.")
        fallback_used = response == fallback and fallback != ""
        if self.budget:
            self.budget.record_llm_call(active_task, active_role, active_model, cache_hit=False)
            if fallback_used:
                self.budget.record_fallback(f"{active_task}_fallback")
        self.cache[key] = {"response": response, "remote": self.enabled}
        append_jsonl(
            [
                {
                    "prompt_hash": key,
                    "provider": self.provider,
                    "model": active_model,
                    "actual_model": active_model,
                    "model_role": active_role,
                    "task_type": active_task,
                    "cache_hit": False,
                    "fallback_used": fallback_used,
                    "remote": self.enabled,
                    "response": response,
                }
            ],
            self.cache_path,
        )
        return response


def parse_json_response(text: str, fallback: dict) -> dict:
    """Parse JSON objects even when a model wraps text around them."""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        value = json.loads(text[start:end])
        return value if isinstance(value, dict) else fallback
    except (ValueError, json.JSONDecodeError):
        return fallback
