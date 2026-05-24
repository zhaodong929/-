"""Text cleaning and offline keyword extraction."""

from __future__ import annotations

import html
import re
from collections import Counter
from typing import Iterable


STOPWORDS = {
    "course",
    "video",
    "this",
    "that",
    "with",
    "from",
    "will",
    "about",
    "课程",
    "学习",
    "介绍",
    "视频",
    "知识",
    "学生",
}


def clean_text(value: object) -> str:
    """Strip HTML markup, escaped whitespace, and repeated spacing."""
    text = "" if value is None else str(value)
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("\\r", " ").replace("\\n", " ")
    return re.sub(r"\s+", " ", text).strip()


def split_tags(value: object) -> list[str]:
    """Parse common pipe, comma, or JSON-like tag strings."""
    text = clean_text(value).strip("[]")
    if not text:
        return []
    return [part.strip(" '\"") for part in re.split(r"[|,;，、]", text) if part.strip(" '\"")]


def keyword_tokens(text: str) -> list[str]:
    """Tokenize English words, ID-like words, and Chinese 2-4 char chunks."""
    cleaned = clean_text(text).lower()
    latin = re.findall(r"[a-z][a-z0-9_+-]{1,}", cleaned)
    chinese_runs = re.findall(r"[\u4e00-\u9fff]{2,}", cleaned)
    chinese = []
    for run in chinese_runs:
        chinese.extend(run[index : index + 4] for index in range(0, max(1, len(run) - 1), 2))
    return [token for token in latin + chinese if token not in STOPWORDS and len(token) > 1]


def extract_keywords(text: str, top_n: int = 8, extras: Iterable[str] = ()) -> list[str]:
    """Return deterministic keyword-style tags for offline operation."""
    counter = Counter(keyword_tokens(text))
    for value in extras:
        token = clean_text(value)
        if token:
            counter[token] += 5
    return [token for token, _ in counter.most_common(top_n)]
