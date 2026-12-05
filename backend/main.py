from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent / '.env'
load_dotenv(dotenv_path=env_path)

from database.db import init_db, engine
from routers import resume, job_match, chat, dashboard, tracker, interview

app = FastAPI(
    title="ResumeAI — Explainable ATS, Semantic Matcher & Career Copilot",
    description="Multi-format NLP/ML resume analyzer with 3-signal semantic job matching, SHAP XAI, Kanban tracker, and scored mock interviews",
    version="2.0.0",
)


def get_cors_origins() -> list[str]:
    """Read explicit browser origins without allowing arbitrary websites."""
    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    origins = [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]
    if not origins or "*" in origins:
        raise RuntimeError("CORS_ORIGINS must contain one or more explicit origins")
    return origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(resume.router)
app.include_router(job_match.router)
app.include_router(chat.router)
app.include_router(dashboard.router)
app.include_router(tracker.router)
app.include_router(interview.router)


@app.on_event("startup")
def startup():
    """Initialize database on startup."""
    try:
        init_db()
    except Exception as err:
        import logging
        logging.getLogger(__name__).error(f"Database initialization on startup deferred or failed: {err}")


@app.get("/")
def root():
    return {
        "message": "ResumeAI — Explainable ATS & AI Career Copilot API",
        "docs": "/docs",
        "version": "2.0.0",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Confirm that the API can connect to its configured database."""
    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")
    return {"status": "ready"}
