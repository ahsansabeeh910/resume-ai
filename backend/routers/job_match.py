import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.db import get_db
from models.schemas import (
    FetchJobUrlRequest,
    FetchJobUrlResponse,
    JobMatchRequest,
    JobMatchResult,
    TailorResult,
)
from services.job_matcher import analyze_job_match, tailor_resume_for_job
from services.job_scraper import fetch_job_description_from_url
from services.security import get_owned_resume, limit_job_match

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/job-match", tags=["Job Match"])


@router.post("", response_model=JobMatchResult, dependencies=[Depends(limit_job_match)])
async def match_resume_to_job(
    request: JobMatchRequest,
    db: Session = Depends(get_db),
):
    """Compare a supplied resume with a job description using 3-signal matching + SHAP."""
    resume_text = request.resume_text

    if request.resume_id and not resume_text:
        resume = get_owned_resume(db, request.resume_id, request.resume_token)
        resume_text = resume.raw_text

    if not resume_text:
        raise HTTPException(status_code=400, detail="Resume text or resume_id is required")

    try:
        return JobMatchResult(**analyze_job_match(resume_text, request.job_description))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Job match analysis failed")
        raise HTTPException(status_code=500, detail="Job matching failed. Please try again.")


@router.post("/fetch-url", response_model=FetchJobUrlResponse, dependencies=[Depends(limit_job_match)])
async def fetch_job_url(request: FetchJobUrlRequest):
    """Safely fetch and extract a public job description from a career portal URL."""
    try:
        data = await fetch_job_description_from_url(request.url)
        return FetchJobUrlResponse(**data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Job URL fetch failed")
        raise HTTPException(status_code=500, detail="Failed to fetch job posting URL.")


@router.post("/tailor", response_model=TailorResult, dependencies=[Depends(limit_job_match)])
async def tailor_resume(
    request: JobMatchRequest,
    db: Session = Depends(get_db),
):
    """Generate tailored STAR bullets, ATS summary, and simulated match score lift for a target JD."""
    resume_text = request.resume_text
    candidate_name = None

    if request.resume_id and not resume_text:
        resume = get_owned_resume(db, request.resume_id, request.resume_token)
        resume_text = resume.raw_text
        candidate_name = resume.name

    if not resume_text:
        raise HTTPException(status_code=400, detail="Resume text or resume_id is required")

    try:
        return TailorResult(**tailor_resume_for_job(resume_text, request.job_description, candidate_name))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Resume tailoring failed")
        raise HTTPException(status_code=500, detail="Resume tailoring failed. Please try again.")
