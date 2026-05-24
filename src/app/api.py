"""Optional FastAPI app for LLM-SKGRec."""

from __future__ import annotations

from fastapi import FastAPI

from src.config import load_config, project_path
from src.service.database import save_feedback
from src.service.recommender_service import RecommenderService
from src.service.schemas import FeedbackRequest, RecommendRequest
from src.utils.io import read_frame


app = FastAPI(title="LLM-SKGRec")
config = load_config()
service = RecommenderService(config)


@app.get("/health")
def health() -> dict:
    """Health status."""
    return {"status": "ok"}


@app.get("/courses")
def courses(limit: int = 100) -> list[dict]:
    """Return processed course rows."""
    return read_frame(project_path(config, "processed_dir") / "courses.csv").head(limit).to_dict("records")


@app.post("/recommend")
def recommend(request: RecommendRequest) -> dict:
    """Return recommendations."""
    values = request.model_dump()
    return service.recommend(values, values.pop("top_k", 10))


@app.post("/feedback")
def feedback(request: FeedbackRequest) -> dict:
    """Save feedback."""
    save_feedback(project_path(config, "database"), request.student_id, request.course_id, request.feedback)
    return {"saved": True}
