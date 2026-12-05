import json
import logging

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from database.db import ChatMessage, get_db
from models.schemas import ChatRequest, ChatResponse
from services.chatbot import chat_with_ai
from services.nlp_engine import check_resume_sections, redact_pii
from services.security import get_owned_resume, limit_chat
from services.skill_extractor import get_recommended_skills

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse, dependencies=[Depends(limit_chat)])
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    """Send a message with resume context (optionally PII-redacted) when its private token matches."""
    resume_data = None
    chat_history: list[dict] = []

    if request.resume_id:
        resume = get_owned_resume(db, request.resume_id, request.resume_token)
        skills = json.loads(resume.skills) if resume.skills else []
        raw_text = resume.raw_text or ""
        sections = check_resume_sections(raw_text)
        recommended = get_recommended_skills(resume.predicted_field or "", skills)

        if request.mask_pii:
            safe_raw = redact_pii(raw_text, resume.name, resume.email, resume.phone)
            resume_data = {
                "name": "[CANDIDATE_NAME]",
                "email": "[REDACTED_EMAIL]",
                "phone": "[REDACTED_PHONE]",
                "skills": skills,
                "education": json.loads(resume.education) if resume.education else [],
                "experience_years": resume.experience_years or 0.0,
                "predicted_field": resume.predicted_field,
                "candidate_level": resume.candidate_level,
                "resume_score": resume.resume_score,
                "no_of_pages": 0,
                "sections": sections,
                "recommended_skills": recommended,
                "raw_text": safe_raw,
            }
        else:
            resume_data = {
                "name": resume.name,
                "email": resume.email,
                "phone": resume.phone,
                "skills": skills,
                "education": json.loads(resume.education) if resume.education else [],
                "experience_years": resume.experience_years or 0.0,
                "predicted_field": resume.predicted_field,
                "candidate_level": resume.candidate_level,
                "resume_score": resume.resume_score,
                "no_of_pages": 0,
                "sections": sections,
                "recommended_skills": recommended,
                "raw_text": raw_text,
            }

        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.resume_id == request.resume_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(20)
            .all()
        )
        chat_history = [
            {"role": message.role, "message": message.message}
            for message in reversed(messages)
        ]

        db.add(
            ChatMessage(
                resume_id=request.resume_id,
                role="user",
                message=request.message,
            )
        )
        db.commit()

    try:
        response_text = await chat_with_ai(
            message=request.message,
            resume_data=resume_data,
            chat_history=chat_history,
        )
    except Exception:
        logger.exception("Chat response generation failed")
        response_text = "Sorry, the AI service is temporarily unavailable. Please try again shortly."

    if request.resume_id:
        db.add(
            ChatMessage(
                resume_id=request.resume_id,
                role="assistant",
                message=response_text,
            )
        )
        db.commit()

    return ChatResponse(role="assistant", message=response_text, pii_redacted=request.mask_pii)


@router.get("/history/{resume_id}")
async def get_chat_history(
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Return chat history only to the browser that owns the resume token."""
    get_owned_resume(db, resume_id, x_resume_token)
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.resume_id == resume_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [
        {
            "role": message.role,
            "message": message.message,
            "created_at": message.created_at.isoformat() if message.created_at else None,
        }
        for message in messages
    ]
