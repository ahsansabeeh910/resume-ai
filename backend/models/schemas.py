from pydantic import BaseModel, Field
from typing import Optional


class ResumeAnalysis(BaseModel):
    id: Optional[int] = None
    # Returned once after upload. The browser keeps it to authorize later requests.
    access_token: Optional[str] = None
    file_format: str = "pdf"
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: list[str] = []
    categorized_skills: dict[str, list[str]] = {}
    education: list[dict] = []
    experience_years: float = 0.0
    no_of_pages: int = 0
    predicted_field: str = ""
    candidate_level: str = ""
    resume_score: int = 0
    sections: dict[str, bool] = {}
    recommended_skills: list[str] = []
    ats_diagnostics: dict = {}


class JobMatchRequest(BaseModel):
    job_description: str = Field(min_length=1, max_length=20_000)
    resume_id: Optional[int] = Field(default=None, gt=0)
    resume_token: Optional[str] = Field(default=None, min_length=24, max_length=64)
    resume_text: Optional[str] = Field(default=None, max_length=100_000)


class JobMatchResult(BaseModel):
    overall_score: float
    tfidf_score: float
    semantic_score: float = 0.0
    skill_overlap_score: float
    match_level: str
    matching_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    total_job_skills: int
    total_resume_skills: int
    shap_explanation: list[dict] = []
    shap_base_value: float = 0.0


class FetchJobUrlRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2_000)


class FetchJobUrlResponse(BaseModel):
    url: str
    title: str
    job_description: str
    char_count: int


class TailorResult(BaseModel):
    candidate_name: str
    current_score: float
    projected_score: float
    score_lift: float
    tailored_summary: str
    priority_keywords_to_add: list[str]
    bullet_rewrites: list[dict]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4_000)
    resume_id: Optional[int] = Field(default=None, gt=0)
    resume_token: Optional[str] = Field(default=None, min_length=24, max_length=64)
    mask_pii: bool = False


class ChatResponse(BaseModel):
    role: str
    message: str
    pii_redacted: bool = False


class DashboardStats(BaseModel):
    total_resumes: int
    average_score: float
    top_skills: list[dict]
    field_distribution: list[dict]
    level_distribution: list[dict]
    recent_analyses: list[dict]


class ApplicationCreate(BaseModel):
    resume_id: int = Field(gt=0)
    resume_token: str = Field(min_length=24, max_length=64)
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=140)
    job_url: Optional[str] = Field(default=None, max_length=500)
    status: str = Field(default="Saved", max_length=30)
    match_score: float = Field(default=0.0, ge=0.0, le=100.0)
    missing_skills: list[str] = []
    notes: str = Field(default="", max_length=2_000)


class ApplicationUpdate(BaseModel):
    resume_id: int = Field(gt=0)
    resume_token: str = Field(min_length=24, max_length=64)
    status: Optional[str] = Field(default=None, max_length=30)
    notes: Optional[str] = Field(default=None, max_length=2_000)
    company: Optional[str] = Field(default=None, max_length=120)
    role: Optional[str] = Field(default=None, max_length=140)


class ApplicationResponse(BaseModel):
    id: int
    resume_id: int
    company: str
    role: str
    job_url: Optional[str] = None
    status: str
    match_score: float
    missing_skills: list[str] = []
    notes: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class InterviewQuestionsRequest(BaseModel):
    resume_id: int = Field(gt=0)
    resume_token: str = Field(min_length=24, max_length=64)
    target_role: Optional[str] = Field(default=None, max_length=120)


class InterviewEvaluateRequest(BaseModel):
    resume_id: int = Field(gt=0)
    resume_token: str = Field(min_length=24, max_length=64)
    question: str = Field(min_length=5, max_length=1_000)
    topic: str = Field(default="General", max_length=80)
    answer: str = Field(min_length=5, max_length=5_000)


class InterviewEvaluationResult(BaseModel):
    overall_score: int
    rubric: dict[str, int]
    verdict: str
    strengths: list[str]
    improvements: list[str]
    star_detected: dict[str, bool]
