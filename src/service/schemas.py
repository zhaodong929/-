"""FastAPI request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RecommendRequest(BaseModel):
    """Recommendation API input."""

    student_id: str = ""
    major: str = ""
    grade: str = ""
    history_courses: list[str] = Field(default_factory=list)
    interests: str = ""
    career_goal: str = ""
    top_k: int = 10


class FeedbackRequest(BaseModel):
    """Feedback API input."""

    student_id: str
    course_id: str
    feedback: str
