"""Recommendation explanation generation."""

from __future__ import annotations

from src.llm.client import LLMClient
from src.llm.prompts import explanation_prompt


def offline_explanation(profile: dict, course: dict, features: dict) -> str:
    """Explain matching features without a remote model."""
    tags = features.get("matched_tags") or course.get("tags", [])
    tags_text = "、".join(tags[:3]) if isinstance(tags, list) else str(tags).replace("|", "、")
    direction = "、".join(profile.get("适合课程方向", [])[:2]) or "当前学习方向"
    return (
        f"该课程覆盖 {tags_text or course.get('category', '相关知识')}，与 {direction} 有匹配；"
        f"语义匹配分 {features.get('semantic_score', 0):.2f}，图结构分 {features.get('graph_score', 0):.2f}，"
        f"基础衔接分 {features.get('prereq_score', 0):.2f}。"
    )


def generate_explanation(profile: dict, course: dict, features: dict, client: LLMClient | None = None) -> str:
    """Generate optional LLM explanation with template fallback."""
    fallback = offline_explanation(profile, course, features)
    if client is None:
        return fallback
    payload = {
        "学生画像": profile,
        "推荐课程": course,
        "推荐原因特征": {
            "semantic_score": features.get("semantic_score", 0.0),
            "graph_score": features.get("graph_score", 0.0),
            "prereq_score": features.get("prereq_score", 0.0),
            "popularity": features.get("popularity", 0.0),
            "matched_tags": features.get("matched_tags", []),
            "difficulty_match": features.get("difficulty_match", 0.0),
            "category_match": features.get("category_match", 0.0),
            "career_goal_match": features.get("career_goal_match", 0.0),
            "recommendation_sources": features.get("recommendation_sources", []),
        },
        "约束": "只能引用输入中提供的事实和分数，不要编造未提供的课程内容、就业结果或学习效果。",
    }
    return client.call_llm(explanation_prompt(payload), fallback)
