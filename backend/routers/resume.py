import json
import logging
import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Header, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from database.db import ChatMessage, JobApplication, Resume, get_db
from models.schemas import ResumeAnalysis
from services.nlp_engine import (
    calculate_resume_score,
    check_resume_sections,
    compute_ats_diagnostics,
    extract_education,
    extract_email,
    extract_experience_years,
    extract_name,
    extract_phone,
    get_candidate_level,
)
from services.parser import extract_resume_document
from services.security import get_owned_resume, limit_upload
from services.skill_extractor import (
    categorize_skills,
    extract_skills,
    get_recommended_skills,
    predict_field,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/resume", tags=["Resume"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
CHUNK_SIZE = 1024 * 1024


def _positive_int_from_env(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return value if value > 0 else default


MAX_UPLOAD_BYTES = _positive_int_from_env("MAX_UPLOAD_BYTES", 10 * 1024 * 1024)
MAX_PDF_PAGES = _positive_int_from_env("MAX_PDF_PAGES", 10)
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}


def _analysis_response(
    resume: Resume,
    *,
    include_access_token: bool = False,
    no_of_pages: int = 0,
    file_format: str = "pdf",
) -> ResumeAnalysis:
    skills = json.loads(resume.skills) if resume.skills else []
    education = json.loads(resume.education) if resume.education else []
    raw_text = resume.raw_text or ""
    sections = check_resume_sections(raw_text)
    ats_diagnostics = compute_ats_diagnostics(raw_text, no_of_pages=max(no_of_pages, 1))

    return ResumeAnalysis(
        id=resume.id,
        access_token=resume.access_token if include_access_token else None,
        file_format=file_format,
        name=resume.name,
        email=resume.email,
        phone=resume.phone,
        skills=skills,
        categorized_skills=categorize_skills(skills),
        education=education,
        experience_years=resume.experience_years or 0.0,
        no_of_pages=no_of_pages,
        predicted_field=resume.predicted_field or "",
        candidate_level=resume.candidate_level or "",
        resume_score=resume.resume_score or 0,
        sections=sections,
        recommended_skills=get_recommended_skills(resume.predicted_field or "", skills),
        ats_diagnostics=ats_diagnostics,
    )


@router.post(
    "/upload",
    response_model=ResumeAnalysis,
    dependencies=[Depends(limit_upload)],
)
async def upload_and_analyze_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload one bounded PDF or DOCX resume and return a private analysis token with ATS X-Ray."""
    orig_name = (file.filename or "").lower()
    is_docx = orig_name.endswith(".docx") or (
        file.content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    if file.content_type not in ALLOWED_CONTENT_TYPES and not (orig_name.endswith(".pdf") or is_docx):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX resume files are accepted")

    ext = ".docx" if is_docx else ".pdf"
    file_path = UPLOAD_DIR / f"{uuid4().hex}{ext}"
    bytes_written = 0
    try:
        with file_path.open("xb") as destination:
            first_chunk = await file.read(CHUNK_SIZE)
            if not is_docx and not first_chunk.startswith(b"%PDF-"):
                raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF")
            if is_docx and not first_chunk.startswith(b"PK\x03\x04"):
                raise HTTPException(status_code=400, detail="The uploaded file is not a valid DOCX archive")

            bytes_written = len(first_chunk)
            if bytes_written > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=f"Resumes must be at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MB",
                )
            destination.write(first_chunk)

            while chunk := await file.read(CHUNK_SIZE):
                bytes_written += len(chunk)
                if bytes_written > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Resumes must be at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MB",
                    )
                destination.write(chunk)

        text, no_of_pages, fmt = extract_resume_document(str(file_path))
        if no_of_pages > MAX_PDF_PAGES:
            raise HTTPException(
                status_code=413,
                detail=f"Resumes must contain at most {MAX_PDF_PAGES} pages",
            )

        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from this file. Scanned/image-only PDFs cannot be read without an embedded text layer.",
            )

        name = extract_name(text)
        email = extract_email(text)
        phone = extract_phone(text)
        education = extract_education(text)
        experience_years = extract_experience_years(text)
        skills = extract_skills(text)
        predicted_field = predict_field(skills)
        sections = check_resume_sections(text)

        db_resume = Resume(
            name=name,
            email=email,
            phone=phone,
            skills=json.dumps(skills),
            experience_years=experience_years,
            education=json.dumps(education),
            resume_score=calculate_resume_score(sections),
            predicted_field=predicted_field,
            candidate_level=get_candidate_level(no_of_pages, experience_years),
            raw_text=text,
            access_token=uuid4().hex + uuid4().hex[:11],
        )
        db.add(db_resume)
        db.commit()
        db.refresh(db_resume)

        return _analysis_response(
            db_resume,
            include_access_token=True,
            no_of_pages=no_of_pages,
            file_format=fmt,
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Resume analysis failed")
        raise HTTPException(status_code=500, detail="Resume analysis failed. Please try another PDF or DOCX.")
    finally:
        await file.close()
        if file_path.exists():
            file_path.unlink()


@router.get("/{resume_id}", response_model=ResumeAnalysis)
async def get_resume(
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Retrieve only the resume analysis owned by the supplied browser token."""
    return _analysis_response(get_owned_resume(db, resume_id, x_resume_token))


@router.delete("/{resume_id}", status_code=204)
async def delete_resume(
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Delete a resume, its chat history, and all tracked applications associated with it."""
    resume = get_owned_resume(db, resume_id, x_resume_token)
    db.query(ChatMessage).filter(ChatMessage.resume_id == resume.id).delete()
    db.query(JobApplication).filter(JobApplication.resume_id == resume.id).delete()
    db.delete(resume)
    db.commit()
    return Response(status_code=204)
