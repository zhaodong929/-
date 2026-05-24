"""Prompt templates for optional DashScope enhancement."""

from __future__ import annotations

import json


def profile_prompt(values: dict) -> str:
    """Build student profile JSON prompt."""
    return (
        "你是课程推荐画像生成器。仅输出 JSON。\n"
        f"输入: {json.dumps(values, ensure_ascii=False)}\n"
        '输出结构: {"基础能力":[],"兴趣方向":[],"职业目标":"","适合课程方向":[],"学习阶段":"","不适合课程":[]}'
    )


def course_tag_prompt(values: dict) -> str:
    """Build course tag extraction JSON prompt."""
    return (
        "你是课程知识标签抽取器。仅输出 JSON。\n"
        f"输入: {json.dumps(values, ensure_ascii=False)}\n"
        '输出结构: {"知识点":[],"课程类别":"","难度":"","适合人群":[],"职业方向":[]}'
    )


def course_tag_batch_prompt(values: list[dict]) -> str:
    """Build batch course tag extraction prompt."""
    return (
        "你是课程知识标签抽取器。仅输出 JSON list，不要输出解释。\n"
        f"输入课程列表: {json.dumps(values, ensure_ascii=False)}\n"
        '每个元素结构: {"course_id":"","knowledge_points":[],"category":"","difficulty":"","career_directions":[],"suitable_learners":[]}'
    )


def teacher_score_prompt(values: dict) -> str:
    """Build teacher score JSON prompt."""
    return (
        "你是严格的课程推荐教师模型。基于画像与候选课程打 1 到 5 分，仅输出 JSON。\n"
        f"输入: {json.dumps(values, ensure_ascii=False)}\n"
        '输出结构: {"score": 1, "reason": ""}'
    )


def teacher_score_batch_prompt(values: dict) -> str:
    """Build one-user multi-candidate teacher scoring prompt."""
    return (
        "你是严格的课程推荐教师模型。请为同一学生的一组候选课程逐一打 1 到 5 分。仅输出 JSON。\n"
        f"输入: {json.dumps(values, ensure_ascii=False)}\n"
        '输出结构: {"student_id":"","scores":[{"course_id":"","score":1,"reason":""}]}'
    )


def explanation_prompt(values: dict) -> str:
    """Build natural-language explanation prompt."""
    return (
        "请用简洁中文解释这门课为何适合该学生。"
        "只能引用输入中提供的事实、标签和分数，不要编造未提供的信息。输入: "
        + json.dumps(values, ensure_ascii=False)
    )
