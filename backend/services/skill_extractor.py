import json
import os
import re

# Load skills database
_skills_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'skills.json')
with open(_skills_path, 'r', encoding='utf-8') as f:
    _skills_data = json.load(f)

SKILLS_BY_CATEGORY = _skills_data['skills']
FIELD_KEYWORDS = _skills_data['field_keywords']

# Flatten all skills for quick lookup
ALL_SKILLS = set()
for category_skills in SKILLS_BY_CATEGORY.values():
    ALL_SKILLS.update(skill.lower() for skill in category_skills)

ACRONYM_SKILLS = {
    "r", "c#", "c++", "go", "ai", "ml", "nlp", "sql", "etl", "aws", "gcp",
    "llm", "llms", "rag", "mcp", "css", "php", "ios", "dbt", "vllm",
    "ci/cd", "ui/ux", "mlops", "shap", "faiss", "trpc", "html", "rest api",
}


def _format_skill(skill: str) -> str:
    if skill in ACRONYM_SKILLS or len(skill) <= 2:
        return skill.upper()
    return skill.title()


def extract_skills(text: str) -> list[str]:
    """Extract skills from resume text using boundary-safe matching for short/symbolic tokens."""
    text_lower = text.lower()
    found_skills = set()

    for skill in ALL_SKILLS:
        # Use non-alphanumeric boundary checks for short or symbolic tokens (e.g. r, go, rag, mcp, c#, c++)
        if len(skill) <= 3 or any(ch in skill for ch in "+#."):
            pattern = r'(?<![a-z0-9])' + re.escape(skill) + r'(?![a-z0-9])'
            if re.search(pattern, text_lower):
                found_skills.add(skill)
        elif skill in text_lower:
            found_skills.add(skill)

    return sorted([_format_skill(s) for s in found_skills])


def categorize_skills(skills: list[str]) -> dict[str, list[str]]:
    """Categorize extracted skills by domain."""
    categorized = {}
    for category, category_skills in SKILLS_BY_CATEGORY.items():
        cat_set = {cs.lower() for cs in category_skills}
        matched = [s for s in skills if s.lower() in cat_set]
        if matched:
            category_name = category.replace('_', ' ').title().replace('Ai ', 'AI ').replace('Ui Ux', 'UI/UX')
            categorized[category_name] = matched

    return categorized


def predict_field(skills: list[str]) -> str:
    """Predict the most likely career field based on skills."""
    skills_lower = {s.lower() for s in skills}
    field_scores = {}

    for field, keywords in FIELD_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in skills_lower)
        if score > 0:
            field_scores[field] = score

    if field_scores:
        return max(field_scores, key=field_scores.get)
    return "General"


def get_recommended_skills(predicted_field: str, current_skills: list[str]) -> list[str]:
    """Get modern 2026 skill recommendations based on predicted field."""
    recommendations = {
        "AI / LLM Engineering": [
            'LangGraph', 'RAG', 'MCP', 'PGVector', 'FastAPI', 'Docker',
            'Fine-Tuning', 'SHAP', 'MLflow', 'vLLM', 'Evaluations', 'Python'
        ],
        "Data Science": [
            'RAG', 'PyTorch', 'Scikit-Learn', 'SHAP', 'MLOps', 'PGVector',
            'Predictive Modeling', 'Data Visualization', 'Apache Spark', 'Streamlit', 'SQL', 'Docker'
        ],
        "Web Development": [
            'Next.js', 'TypeScript', 'React', 'FastAPI', 'Supabase', 'Tailwind',
            'Docker', 'PostgreSQL', 'Playwright', 'CI/CD', 'Redis', 'GraphQL'
        ],
        "Mobile Development": [
            'Flutter', 'Kotlin', 'Swift', 'React Native', 'Expo', 'Firebase',
            'SQLite', 'REST API', 'CI/CD', 'Jetpack Compose'
        ],
        "DevOps": [
            'Kubernetes', 'Terraform', 'AWS', 'Docker', 'CI/CD', 'OpenTelemetry',
            'Grafana', 'Prometheus', 'Linux', 'Cloud Run', 'GitHub Actions'
        ],
        "UI/UX Design": [
            'Figma', 'Design Systems', 'Prototyping', 'User Research',
            'Wireframing', 'Usability Testing', 'Interaction Design',
            'Visual Design', 'Design Thinking', 'Information Architecture'
        ],
    }

    current_lower = {s.lower() for s in current_skills}
    field_recs = recommendations.get(predicted_field, recommendations["Web Development"])

    return [s for s in field_recs if s.lower() not in current_lower][:10]
