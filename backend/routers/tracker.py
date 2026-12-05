import json
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session

from database.db import JobApplication, get_db
from models.schemas import ApplicationCreate, ApplicationResponse, ApplicationUpdate
from services.security import get_owned_resume

router = APIRouter(prefix="/api/tracker", tags=["Application Tracker"])

VALID_STATUSES = {"Saved", "Applied", "Interview", "Offer", "Rejected"}


def _serialize_app(app: JobApplication) -> ApplicationResponse:
    return ApplicationResponse(
        id=app.id,
        resume_id=app.resume_id,
        company=app.company,
        role=app.role,
        job_url=app.job_url,
        status=app.status,
        match_score=float(app.match_score or 0.0),
        missing_skills=json.loads(app.missing_skills) if app.missing_skills else [],
        notes=app.notes or "",
        created_at=app.created_at.isoformat() if app.created_at else None,
        updated_at=app.updated_at.isoformat() if app.updated_at else None,
    )


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """List all tracked job applications owned by this resume session."""
    get_owned_resume(db, resume_id, x_resume_token)
    rows = (
        db.query(JobApplication)
        .filter(JobApplication.resume_id == resume_id)
        .order_by(JobApplication.updated_at.desc())
        .all()
    )
    return [_serialize_app(row) for row in rows]


@router.post("", response_model=ApplicationResponse, status_code=201)
async def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
):
    """Save a job match or target role to the candidate's Kanban tracker."""
    get_owned_resume(db, payload.resume_id, payload.resume_token)
    status = payload.status if payload.status in VALID_STATUSES else "Saved"

    row = JobApplication(
        resume_id=payload.resume_id,
        company=payload.company.strip(),
        role=payload.role.strip(),
        job_url=payload.job_url.strip() if payload.job_url else None,
        status=status,
        match_score=payload.match_score,
        missing_skills=json.dumps(payload.missing_skills[:12]),
        notes=payload.notes.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize_app(row)


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
):
    """Move an application across Kanban columns or edit notes."""
    get_owned_resume(db, payload.resume_id, payload.resume_token)
    row = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.resume_id == payload.resume_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Tracked application not found")

    if payload.status is not None:
        if payload.status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}")
        row.status = payload.status
    if payload.notes is not None:
        row.notes = payload.notes.strip()
    if payload.company is not None and payload.company.strip():
        row.company = payload.company.strip()
    if payload.role is not None and payload.role.strip():
        row.role = payload.role.strip()
    row.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(row)
    return _serialize_app(row)


@router.delete("/{app_id}", status_code=204)
async def delete_application(
    app_id: int,
    resume_id: int,
    x_resume_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Delete a tracked job application."""
    get_owned_resume(db, resume_id, x_resume_token)
    row = (
        db.query(JobApplication)
        .filter(JobApplication.id == app_id, JobApplication.resume_id == resume_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Tracked application not found")
    db.delete(row)
    db.commit()
    return Response(status_code=204)
