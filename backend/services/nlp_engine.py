import re
from datetime import datetime, timezone
from functools import lru_cache

import spacy


@lru_cache(maxsize=1)
def get_nlp():
    """Load the model lazily so health checks do not require NLP initialization."""
    return spacy.load('en_core_web_sm')


STRONG_ACTION_VERBS = {
    "architected", "engineered", "built", "designed", "developed", "deployed",
    "optimized", "automated", "scaled", "reduced", "increased", "improved",
    "accelerated", "implemented", "launched", "led", "spearheaded", "mentored",
    "migrated", "refactored", "streamlined", "orchestrated", "integrated",
    "quantified", "validated", "benchmarked", "trained", "fine-tuned", "shipped",
}

WEAK_CLICHE_PHRASES = [
    "responsible for",
    "worked on",
    "helped with",
    "duties included",
    "hardworking",
    "team player",
    "go-getter",
    "detail-oriented",
    "passionate about",
    "references available upon request",
]


def extract_name(text: str) -> str | None:
    """Extract person name from resume text using NER with header heuristic fallback."""
    doc = get_nlp()(text[:500])
    for ent in doc.ents:
        if ent.label_ == 'PERSON':
            name = ent.text.strip()
            if 1 < len(name.split()) <= 4:
                return name

    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if lines:
        first_line = lines[0]
        if len(first_line.split()) <= 4 and re.match(r'^[A-Za-z\s.\-]+$', first_line):
            return first_line

    return None


def extract_email(text: str) -> str | None:
    """Extract email address from resume text."""
    pattern = r'[\w.+-]+@[\w-]+\.[\w.]+'
    match = re.search(pattern, text)
    return match.group().strip().rstrip('.') if match else None


def extract_phone(text: str) -> str | None:
    """Extract phone number from resume text."""
    patterns = [
        r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        r'(\+?\d{1,3}[-.\s]?)?\d{10}',
        r'(\+?\d{1,3}[-.\s]?)?\d{5}[-.\s]?\d{5}',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group().strip()
    return None


def extract_education(text: str) -> list[dict]:
    """Extract education details from resume text."""
    education_keywords = [
        'b.tech', 'b.e', 'b.sc', 'b.com', 'b.a', 'btech', 'bachelor',
        'm.tech', 'm.e', 'm.sc', 'm.com', 'm.a', 'mtech', 'master',
        'ph.d', 'phd', 'doctorate',
        'mba', 'bba', 'bca', 'mca',
        'diploma', 'certification', 'certificate',
        'high school', 'secondary', 'intermediate', '12th', '10th',
    ]

    education = []
    doc = get_nlp()(text)

    for ent in doc.ents:
        if ent.label_ == 'ORG':
            context = text[max(0, ent.start_char - 100):ent.end_char + 100].lower()
            for keyword in education_keywords:
                if keyword in context:
                    education.append({
                        'institution': ent.text,
                        'degree': keyword.upper()
                    })
                    break

    text_lower = text.lower()
    for keyword in education_keywords[:15]:
        if keyword in text_lower:
            idx = text_lower.index(keyword)
            context = text[max(0, idx - 20):idx + 80].strip()
            line = context.split('\n')[0] if '\n' in context else context
            if line and not any(e['degree'] == keyword.upper() for e in education):
                education.append({
                    'institution': line[:60],
                    'degree': keyword.upper()
                })

    return education[:5]


def extract_experience_years(text: str) -> float:
    """Estimate years of experience from explicit phrases OR employment date ranges."""
    patterns = [
        r'(\d+(?:\.\d+)?)\+?\s*years?\s*(?:of\s+)?(?:experience|exp)',
        r'experience\s*(?:of\s+)?(\d+(?:\.\d+)?)\+?\s*years?',
        r'(\d+(?:\.\d+)?)\+?\s*yrs?\s*(?:of\s+)?(?:experience|exp)',
    ]

    text_lower = text.lower()
    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            return round(float(match.group(1)), 1)

    # Secondary heuristic: parse employment date ranges inside Experience section (e.g., 2022 - Present, Jan 2021 - Jun 2024)
    exp_match = re.search(r'(?:work\s+experience|professional\s+experience|experience|employment)(.*?)(?:education|projects|skills|certifications|achievements|\Z)', text_lower, re.S)
    scope_text = exp_match.group(1) if exp_match else ""
    if scope_text:
        current_year = datetime.now(timezone.utc).year
        range_matches = re.findall(r'\b(20\d{2}|19\d{2})\s*(?:-|–|—|to)\s*(20\d{2}|present|current|now)\b', scope_text)
        total_years = 0.0
        for start_str, end_str in range_matches:
            start_yr = int(start_str)
            end_yr = current_year if end_str in {"present", "current", "now"} else int(end_str)
            if 1990 <= start_yr <= end_yr <= current_year + 1:
                total_years += min(end_yr - start_yr, 15)
        if total_years > 0:
            return round(min(total_years, 30.0), 1)

    return 0.0


def get_candidate_level(no_of_pages: int, experience_years: float) -> str:
    """Determine candidate level based on resume length and experience."""
    if experience_years >= 5 or no_of_pages >= 3:
        return "Experienced"
    elif experience_years >= 2 or no_of_pages == 2:
        return "Intermediate"
    else:
        return "Fresher"


def check_resume_sections(text: str) -> dict:
    """Check which important sections are present in the resume."""
    text_lower = text.lower()
    sections = {
        'objective': any(kw in text_lower for kw in ['objective', 'summary', 'about me', 'profile summary', 'career objective']),
        'education': any(kw in text_lower for kw in ['education', 'academic', 'qualification', 'degree']),
        'experience': any(kw in text_lower for kw in ['experience', 'work history', 'employment', 'professional experience']),
        'skills': any(kw in text_lower for kw in ['skills', 'technical skills', 'competencies', 'expertise']),
        'projects': any(kw in text_lower for kw in ['project', 'projects', 'personal project']),
        'achievements': any(kw in text_lower for kw in ['achievement', 'accomplishment', 'award', 'honor', 'recognition']),
        'certifications': any(kw in text_lower for kw in ['certification', 'certificate', 'certified', 'license']),
        'declaration': any(kw in text_lower for kw in ['declaration', 'i hereby declare']),
    }
    return sections


def calculate_resume_score(sections: dict) -> int:
    """Calculate resume quality score based on sections present."""
    weights = {
        'objective': 10,
        'education': 15,
        'experience': 20,
        'skills': 15,
        'projects': 15,
        'achievements': 10,
        'certifications': 10,
        'declaration': 5,
    }
    score = sum(weights[section] for section, present in sections.items() if present)
    return min(score, 100)


def compute_ats_diagnostics(text: str, no_of_pages: int = 1) -> dict:
    """Run ATS X-Ray diagnostics: readability, metrics density, strong action verbs, and clichés."""
    text_lower = text.lower()
    words = re.findall(r'\b\w+\b', text)
    word_count = len(words)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullet_lines = [ln for ln in lines if re.match(r'^[\-\•\*\▪\➢]', ln) or len(ln) >= 45]

    # Quantifiable metrics (percentages, currency, latencies, multipliers, K/M scale numbers)
    metrics = re.findall(
        r'(?:\b\d+(?:\.\d+)?%|\b\d+(?:\.\d+)?\s*(?:x|ms|s|k\+?|m\+?|gb|tb|users?|requests?)\b|[\$₹€]\s*\d+(?:[.,]\d+)?[kKmMbB]?)',
        text,
        re.I,
    )
    quantified_count = len(metrics)

    # Strong action verbs found
    word_set = {w.lower() for w in words}
    action_verbs_found = sorted([v.title() for v in STRONG_ACTION_VERBS if v in word_set])

    # Weak phrases / clichés
    weak_phrases_found = [phrase for phrase in WEAK_CLICHE_PHRASES if phrase in text_lower]

    # Contact & Links check
    has_github = "github.com" in text_lower
    has_linkedin = "linkedin.com" in text_lower

    # Compute ATS Readability & Impact Score (0-100)
    ats_score = 40
    if 300 <= word_count <= 950:
        ats_score += 20
    elif 180 <= word_count <= 1300:
        ats_score += 12
    else:
        ats_score += 5

    ats_score += min(quantified_count * 4, 20)
    ats_score += min(len(action_verbs_found) * 2, 14)
    if has_github or has_linkedin:
        ats_score += 6
    ats_score -= min(len(weak_phrases_found) * 4, 15)
    ats_score = max(0, min(100, ats_score))

    tips: list[str] = []
    if quantified_count < 3:
        tips.append("Add quantifiable impact metrics (%, ms, $, users served) to at least 3 project/experience bullets.")
    if len(action_verbs_found) < 4:
        tips.append("Start bullets with strong engineering action verbs (Architected, Engineered, Automated, Optimized).")
    if weak_phrases_found:
        tips.append(f"Replace passive clichés ({', '.join(weak_phrases_found[:3])}) with outcome-driven verbs.")
    if word_count < 250:
        tips.append("Resume text is concise (<250 words). Add deeper technical details on projects and architecture.")
    elif word_count > 1050:
        tips.append("Resume exceeds 1,050 words; tighten bullets so recruiters can scan it in under 10 seconds.")
    if not has_github and not has_linkedin:
        tips.append("Include clickable GitHub and LinkedIn profile URLs in your header.")
    if not tips:
        tips.append("Strong ATS formatting and impact density! Tailor top bullets per target Job Description.")

    return {
        "ats_readability_score": ats_score,
        "word_count": word_count,
        "bullet_count": len(bullet_lines),
        "quantified_metrics_count": quantified_count,
        "action_verbs_found": action_verbs_found[:12],
        "weak_phrases_found": weak_phrases_found,
        "has_github": has_github,
        "has_linkedin": has_linkedin,
        "raw_text_preview": text[:2500],
        "tips": tips,
    }


def redact_pii(text: str, name: str | None = None, email: str | None = None, phone: str | None = None) -> str:
    """Mask PII fields before dispatching resume text to external LLM APIs."""
    redacted = text or ""
    if email:
        redacted = redacted.replace(email, "[REDACTED_EMAIL]")
    if phone:
        redacted = redacted.replace(phone, "[REDACTED_PHONE]")
    if name and len(name.strip()) > 2:
        redacted = re.sub(re.escape(name.strip()), "[CANDIDATE_NAME]", redacted, flags=re.I)
    # Catch any remaining email or phone strings
    redacted = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+', '[REDACTED_EMAIL]', redacted)
    redacted = re.sub(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', '[REDACTED_PHONE]', redacted)
    return redacted
