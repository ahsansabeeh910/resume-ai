"""Resume-grounded Mock Interview question generator and 4-axis STAR Rubric evaluator."""

import re

from services.chatbot import INTERVIEW_QUESTION_BANK, _extract_resume_lines
from services.nlp_engine import STRONG_ACTION_VERBS
from services.skill_extractor import extract_skills

EXTENDED_QUESTION_BANK = {
    **INTERVIEW_QUESTION_BANK,
    "llm": "How do you reduce hallucinations in production LLM applications, and how would you evaluate RAG retrieval precision versus generation faithfulness?",
    "rag": "Walk through your chunking, embedding, hybrid search (BM25 + dense vector), and reranking design for a Retrieval-Augmented Generation (RAG) pipeline.",
    "langchain": "When should you use a structured state graph (LangGraph) versus simple sequential chains for multi-step AI agent workflows?",
    "langgraph": "How do you design deterministic state transitions, tool-call retries, and human-in-the-loop checkpoints in LangGraph?",
    "mcp": "Explain how the Model Context Protocol (MCP) standardizes tool and resource discovery between AI agents and external servers.",
    "pgvector": "Compare HNSW and IVFFlat indexes in pgvector—how do you tune recall vs. memory footprint and query latency?",
    "shap": "Explain the theoretical foundation of Shapley values (SHAP) and how local additive feature attributions explain an individual prediction.",
    "supabase": "How does PostgreSQL Row-Level Security (RLS) enforce multi-tenant data isolation in Supabase applications?",
}

STAR_MARKERS = {
    "situation": ["context", "project", "company", "team", "when", "faced", "problem", "challenge", "while building", "at my"],
    "task": ["goal", "objective", "needed to", "responsible", "tasked", "requirement", "had to", "target"],
    "action": list(STRONG_ACTION_VERBS) + ["i built", "i designed", "i implemented", "i used", "i wrote", "i created", "i deployed"],
    "result": ["%", "ms", "seconds", "reduced", "increased", "improved", "achieved", "result", "outcome", "saved", "accuracy", "f1", "users", "latency"],
}


def generate_interview_questions(
    skills: list[str],
    predicted_field: str,
    raw_text: str,
    target_role: str | None = None,
) -> list[dict]:
    """Generate 5 personalized interview questions grounded in extracted skills and resume bullets."""
    questions: list[dict] = []
    used_topics: set[str] = set()

    for skill in skills:
        s_low = skill.lower()
        if s_low in EXTENDED_QUESTION_BANK and s_low not in used_topics:
            used_topics.add(s_low)
            questions.append({
                "id": len(questions) + 1,
                "topic": skill,
                "category": "Technical Deep-Dive",
                "question": EXTENDED_QUESTION_BANK[s_low],
            })
        if len(questions) >= 3:
            break

    role_label = target_role or predicted_field or "Software Engineering"
    resume_lines = _extract_resume_lines(raw_text)
    project_snippet = resume_lines[0] if resume_lines else f"your key {role_label} project using {', '.join(skills[:3]) or 'your core stack'}"

    questions.append({
        "id": len(questions) + 1,
        "topic": "Resume Project Defense",
        "category": "Project Deep-Dive",
        "question": (
            f"On your resume you wrote: \"{project_snippet[:130]}\". "
            "What was the hardest architectural bottleneck you encountered, what trade-offs did you evaluate, and how did you measure success?"
        ),
    })

    questions.append({
        "id": len(questions) + 1,
        "topic": f"{role_label} System Design",
        "category": "System Design & Behavioral",
        "question": (
            f"Imagine you are designing a production {role_label} system from scratch for 100,000 daily active users. "
            "How would you handle latency, observability, error recovery, and testing?"
        ),
    })

    return questions[:5]


def evaluate_interview_answer(
    question: str,
    topic: str,
    answer: str,
    resume_skills: list[str],
) -> dict:
    """Evaluate a candidate's mock interview response on a 4-axis STAR & Technical Rubric (0-100)."""
    ans_clean = answer.strip()
    ans_lower = ans_clean.lower()
    words = re.findall(r"\b\w+\b", ans_clean)
    word_count = len(words)

    # 1. Technical Depth (0-25): domain skills mentioned + topic alignment + vocabulary substance
    mentioned_skills = extract_skills(ans_clean)
    topic_hit = topic.lower() in ans_lower if topic else False
    tech_terms = len(mentioned_skills) + (2 if topic_hit else 0)
    technical_depth = min(25, 6 + tech_terms * 4 + (4 if word_count >= 55 else 0))

    # 2. Quantification & Impact (0-25): concrete metrics (%, ms, counts, latency, scale)
    metrics = re.findall(
        r'(?:\b\d+(?:\.\d+)?%|\b\d+(?:\.\d+)?\s*(?:x|ms|s|k\+?|m\+?|gb|users?|requests?|queries?)\b|[\$₹€]\s*\d+)',
        ans_clean,
        re.I,
    )
    quantification = min(25, 5 + len(metrics) * 7 + (4 if any(w in ans_lower for w in ["latency", "accuracy", "throughput", "cost", "scale", "uptime"]) else 0))

    # 3. STAR Structure & Clarity (0-25)
    star_detected = {
        phase: any(marker in ans_lower for marker in markers)
        for phase, markers in STAR_MARKERS.items()
    }
    star_count = sum(1 for v in star_detected.values() if v)
    star_clarity = min(25, star_count * 5 + (5 if 45 <= word_count <= 260 else (2 if word_count >= 25 else 0)))

    # 4. Role & Question Alignment (0-25): keyword overlap with question + resume skills
    q_words = {w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", question)}
    a_words = {w.lower() for w in words if len(w) >= 4}
    overlap_ratio = (len(q_words & a_words) / max(len(q_words), 1))
    resume_skill_overlap = len({s.lower() for s in mentioned_skills} & {s.lower() for s in resume_skills})
    role_alignment = min(25, int(round(8 + overlap_ratio * 24 + resume_skill_overlap * 3)))

    overall = technical_depth + quantification + star_clarity + role_alignment
    if overall >= 80:
        verdict = "Strong Hire Signal"
    elif overall >= 62:
        verdict = "Solid Answer — Polish Metrics"
    elif overall >= 45:
        verdict = "Developing — Needs Deeper STAR Detail"
    else:
        verdict = "Too Brief — Expand Technical Depth"

    strengths: list[str] = []
    improvements: list[str] = []

    if mentioned_skills:
        strengths.append(f"Grounded your answer with concrete technical concepts ({', '.join(mentioned_skills[:5])}).")
    if star_count >= 3:
        strengths.append("Clear STAR progression connecting context, concrete actions, and outcomes.")
    if metrics:
        strengths.append(f"Included measurable evidence ({', '.join(metrics[:3])}) to prove real impact.")
    if not strengths:
        strengths.append("Directly addressed the prompt with an understandable initial direction.")

    if word_count < 45:
        improvements.append("Aim for 60–150 words (approx. 45–90 seconds spoken) so you cover architecture and trade-offs.")
    if not metrics:
        improvements.append("Quantify the outcome (e.g., latency reduced by 35%, accuracy improved to 94%, or 10k req/min).")
    missing_star = [k.upper() for k, present in star_detected.items() if not present]
    if missing_star:
        improvements.append(f"Explicitly cover missing STAR components: {', '.join(missing_star)}.")
    if len(mentioned_skills) < 2:
        improvements.append(f"Reference specific tools, algorithms, or trade-offs related to {topic} to demonstrate seniority.")

    return {
        "overall_score": overall,
        "rubric": {
            "technical_depth": technical_depth,
            "quantification": quantification,
            "star_clarity": star_clarity,
            "role_alignment": role_alignment,
        },
        "verdict": verdict,
        "strengths": strengths,
        "improvements": improvements,
        "star_detected": star_detected,
    }
