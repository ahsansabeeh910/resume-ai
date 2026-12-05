import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.db import get_db
from models.schemas import (
    InterviewEvaluateRequest,
    InterviewEvaluationResult,
    InterviewQuestionsRequest,
)
from services.interview_engine import evaluate_interview_answer, generate_interview_questions
from services.security import get_owned_resume, limit_chat

router = APIRouter(prefix="/api/interview", tags=["Mock Interview"])


@router.post("/questions", dependencies=[Depends(limit_chat)])
async def get_interview_questions(
    request: InterviewQuestionsRequest,
    db: Session = Depends(get_db),
):
    """Generate 5 resume-grounded technical, project, and system design interview questions."""
    resume = get_owned_resume(db, request.resume_id, request.resume_token)
    skills = json.loads(resume.skills) if resume.skills else []
    questions = generate_interview_questions(
        skills=skills,
        predicted_field=resume.predicted_field or "Software Engineering",
        raw_text=resume.raw_text or "",
        target_role=request.target_role,
    )
    return {
        "candidate_name": resume.name or "Candidate",
        "predicted_field": resume.predicted_field or "Software Engineering",
        "questions": questions,
    }


@router.post("/evaluate", response_model=InterviewEvaluationResult, dependencies=[Depends(limit_chat)])
async def evaluate_answer(
    request: InterviewEvaluateRequest,
    db: Session = Depends(get_db),
):
    """Score a candidate's mock interview response on the 4-axis STAR & Technical Rubric."""
    resume = get_owned_resume(db, request.resume_id, request.resume_token)
    skills = json.loads(resume.skills) if resume.skills else []
    result = evaluate_interview_answer(
        question=request.question,
        topic=request.topic,
        answer=request.answer,
        resume_skills=skills,
    )
    return InterviewEvaluationResult(**result)
