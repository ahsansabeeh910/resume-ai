from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

def _normalize_database_url(url: str) -> str:
    """Normalize Neon/Supabase/Render postgres:// or postgresql:// URLs for psycopg v3."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


DEFAULT_DATABASE_URL = "sqlite:///" + str(BACKEND_DIR / "resume_data.db")
DATABASE_URL = _normalize_database_url((os.getenv("DATABASE_URL") or "").strip() or DEFAULT_DATABASE_URL)
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    pool_pre_ping=not IS_SQLITE,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100))
    email = Column(String(100))
    phone = Column(String(20))
    skills = Column(Text)  # JSON string
    experience_years = Column(Float, default=0.0)
    education = Column(Text)  # JSON string
    resume_score = Column(Integer, default=0)
    predicted_field = Column(String(50))
    candidate_level = Column(String(30))
    raw_text = Column(Text)
    access_token = Column(String(64), unique=True, index=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    resume_id = Column(Integer, nullable=True)
    role = Column(String(20))  # 'user' or 'assistant'
    message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    resume_id = Column(Integer, index=True, nullable=False)
    company = Column(String(120), nullable=False)
    role = Column(String(140), nullable=False)
    job_url = Column(String(500), nullable=True)
    status = Column(String(30), default="Saved", nullable=False)  # Saved, Applied, Interview, Offer, Rejected
    match_score = Column(Float, default=0.0)
    missing_skills = Column(Text, default="[]")  # JSON string
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    """Create tables and apply the small compatibility migration used by this app."""
    Base.metadata.create_all(bind=engine)
    _ensure_access_token_column()


def _ensure_access_token_column():
    """Add per-resume access tokens to databases created by earlier releases."""
    columns = {column["name"] for column in inspect(engine).get_columns("resumes")}
    if "access_token" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE resumes ADD COLUMN access_token VARCHAR(64)"))
        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_resumes_access_token "
                "ON resumes (access_token)"
            )
        )


def get_db():
    """Dependency for getting database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
