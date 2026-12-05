import json
from collections import Counter

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from database.db import get_db
from models.schemas import DashboardStats
from services.security import get_owned_resume

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Return a personal dashboard rather than aggregating every visitor's data."""
    resume = get_owned_resume(db, resume_id, x_resume_token)
    skills = json.loads(resume.skills) if resume.skills else []
    skill_counts = Counter(skills)

    return DashboardStats(
        total_resumes=1,
        average_score=float(resume.resume_score or 0),
        top_skills=[
            {"name": skill, "count": count}
            for skill, count in skill_counts.most_common(10)
        ],
        field_distribution=(
            [{"name": resume.predicted_field, "count": 1}]
            if resume.predicted_field
            else []
        ),
        level_distribution=(
            [{"name": resume.candidate_level, "count": 1}]
            if resume.candidate_level
            else []
        ),
        recent_analyses=[
            {
                "id": resume.id,
                "name": resume.name or "Unknown",
                "field": resume.predicted_field or "N/A",
                "score": resume.resume_score or 0,
                "level": resume.candidate_level or "N/A",
                "date": resume.created_at.strftime("%Y-%m-%d %H:%M") if resume.created_at else "N/A",
            }
        ],
    )
