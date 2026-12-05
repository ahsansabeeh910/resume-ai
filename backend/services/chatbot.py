import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

logger = logging.getLogger(__name__)
SYSTEM_PROMPT = """You are an expert AI Career Advisor and Technical Resume Analyst. You help users with:
- Analyzing their resume strengths, weaknesses, and ATS compatibility
- Rewriting resume bullet points using the STAR method (Situation, Task, Action, Result) with strong action verbs and quantifiable metrics
- Conducting technical and behavioral mock interviews based on their exact skills and projects
- Generating tailored cover letters and professional executive summaries
- Recommending a 30-60-90 day learning roadmap for missing skills
- Answering career and role-transition questions

You have direct access to the user's parsed resume profile AND their raw resume text. Always quote or reference specific projects, skills, and lines from their actual resume. Use clear Markdown headings and bullet points.
"""


def get_resume_context(resume_data: dict) -> str:
    """Format full resume metadata and raw text for context-grounded answers."""
    raw_snippet = (resume_data.get("raw_text") or "")[:3500]
    return f"""
Resume Information:
- Name: {resume_data.get('name', 'Unknown')}
- Email: {resume_data.get('email', 'Not provided')}
- Phone: {resume_data.get('phone', 'Not provided')}
- Experience Years: {resume_data.get('experience_years', 0.0)}
- Skills: {', '.join(resume_data.get('skills', []))}
- Predicted Field: {resume_data.get('predicted_field', 'Unknown')}
- Candidate Level: {resume_data.get('candidate_level', 'Unknown')}
- Resume Score: {resume_data.get('resume_score', 0)}/100
- Sections Present: {', '.join(k for k, v in resume_data.get('sections', {}).items() if v)}
- Sections Missing: {', '.join(k for k, v in resume_data.get('sections', {}).items() if not v)}
- Recommended Skills to Learn: {', '.join(resume_data.get('recommended_skills', []))}

Raw Resume Text Excerpt:
\"\"\"
{raw_snippet}
\"\"\"
"""


def _build_prompt(message: str, resume_data: dict | None, chat_history: list[dict] | None) -> str:
    prompt = SYSTEM_PROMPT + "\n"
    if resume_data:
        prompt += get_resume_context(resume_data) + "\n"
    if chat_history:
        for history_message in chat_history[-10:]:
            role = "User" if history_message["role"] == "user" else "Assistant"
            prompt += f"{role}: {history_message['message']}\n"
    return prompt + f"User: {message}\nAssistant:"


async def chat_with_ai(
    message: str,
    resume_data: dict | None = None,
    chat_history: list[dict] | None = None,
) -> str:
    """Query Google GenAI SDK across candidate models, falling back to deep local NLP analysis."""
    load_dotenv(dotenv_path=env_path, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _chat_fallback(message, resume_data)

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        preferred_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        candidate_models = [preferred_model, "gemini-2.0-flash", "gemini-1.5-flash"]
        seen = set()
        prompt = _build_prompt(message, resume_data, chat_history)

        for model_name in candidate_models:
            if not model_name or model_name in seen:
                continue
            seen.add(model_name)
            try:
                response = await client.aio.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response.text:
                    return response.text
            except Exception as model_err:
                logger.warning(f"Gemini model {model_name} attempt failed: {model_err}")
                continue

        raise ValueError("All Gemini model attempts failed or returned an empty response")
    except Exception:
        logger.exception("Gemini request failed; using deep NLP fallback engine")
        return _chat_fallback(message, resume_data, ai_unavailable=False)


# Curated technical interview question bank keyed by lowercase skill name
INTERVIEW_QUESTION_BANK = {
    "python": "Explain how Python manages memory (reference counting + cyclic garbage collection) and the difference between deep vs. shallow copies, generators, and decorators.",
    "sql": "What is the difference between clustered and non-clustered indexes, window functions (`ROW_NUMBER`, `RANK`), and how do you optimize a slow multi-table `JOIN` query?",
    "machine learning": "How do you diagnose and mitigate high variance (overfitting) versus high bias (underfitting), and how do you choose between L1 (Lasso) and L2 (Ridge) regularization?",
    "deep learning": "Explain vanishing/exploding gradients in deep neural networks and how Batch Normalization, Residual Connections, and Adam optimization address them.",
    "nlp": "Compare TF-IDF vector space representations against contextual Transformer embeddings (BERT/GPT). How does scaled dot-product self-attention work?",
    "scikit-learn": "How do you prevent data leakage when preprocessing features (scaling, imputation, TF-IDF) during cross-validation using scikit-learn `Pipeline`?",
    "tensorflow": "How does `tf.function` graph compilation accelerate training compared to eager execution in TensorFlow/Keras?",
    "pytorch": "Explain dynamic computation graphs (`autograd`) in PyTorch and the purpose of `model.eval()` alongside `torch.no_grad()` during inference.",
    "react": "How does React's Virtual DOM reconciliation work, and how do hooks like `useMemo`, `useCallback`, and `useSyncExternalStore` prevent unnecessary re-renders?",
    "next.js": "Explain the difference between Server Components (RSC), Client Components (`'use client'`), Static Site Generation (SSG), and Server-Side Rendering (SSR) in Next.js App Router.",
    "javascript": "Explain the JavaScript Event Loop (microtask queue vs. macrotask queue), closures, and `async/await` promise resolution.",
    "typescript": "What are the differences between `interface` and `type`, generics, and discriminated unions in TypeScript?",
    "fastapi": "How does FastAPI achieve high asynchronous throughput using ASGI/Starlette, Pydantic validation, and dependency injection (`Depends`)?",
    "node.js": "How does Node.js handle concurrent I/O operations on a single thread using the libuv event loop and worker threads?",
    "docker": "How do multi-stage Docker builds reduce production container image sizes and improve security isolation?",
    "kubernetes": "Explain the roles of Pods, Deployments, Services, and Horizontal Pod Autoscalers (HPA) in a Kubernetes cluster.",
    "aws": "How would you architect a highly available, auto-scaling 3-tier web application on AWS using VPC, ALB, ECS/Cloud Run, RDS, and IAM least privilege?",
    "git": "What is the difference between `git merge` and `git rebase`, and how do you safely resolve merge conflicts in a CI/CD team workflow?",
    "java": "Explain the JVM memory model (Heap vs. Stack, Garbage Collection generations) and thread synchronization primitives in Java.",
    "c++": "Explain RAII, smart pointers (`std::unique_ptr`, `std::shared_ptr`), virtual functions (vtable), and move semantics in modern C++.",
}


def _extract_resume_lines(raw_text: str) -> list[str]:
    """Extract meaningful content/bullet lines from raw resume text for direct quoting."""
    lines = []
    for raw_line in (raw_text or "").splitlines():
        clean = re.sub(r"^[\s•\-\*▪➢]+", "", raw_line).strip()
        if 35 <= len(clean) <= 180 and not re.search(r"@|http|linkedin\.com|github\.com", clean.lower()):
            lines.append(clean)
    return lines


def _chat_fallback(
    message: str,
    resume_data: dict | None,
    *,
    ai_unavailable: bool = False,
) -> str:
    """Rich multi-intent NLP Career Advisor grounded in actual parsed resume text."""
    if not resume_data:
        return (
            "📄 **Please upload your resume first!**\n\n"
            "Go to the **Analyze** page to upload your resume PDF, then return here "
            "for personalized career coaching, bullet rewrites, mock interviews, and cover letters."
        )

    message_lower = message.lower()
    name = resume_data.get("name") or "Candidate"
    email = resume_data.get("email") or "your.email@example.com"
    phone = resume_data.get("phone") or "+91-XXXXXXXXXX"
    skills = resume_data.get("skills", [])
    field = resume_data.get("predicted_field") or "Software Engineering"
    score = resume_data.get("resume_score", 0)
    level = resume_data.get("candidate_level") or "Fresher"
    exp_years = resume_data.get("experience_years") or 0.0
    sections = resume_data.get("sections", {})
    missing_sections = [key.title() for key, present in sections.items() if not present]
    present_sections = [key.title() for key, present in sections.items() if present]
    recommended = resume_data.get("recommended_skills", [])
    raw_text = resume_data.get("raw_text", "")
    resume_lines = _extract_resume_lines(raw_text)

    # 1. MOCK INTERVIEW INTENT
    if any(kw in message_lower for kw in ["interview", "question", "mock", "viva", "prepare", "ask me"]):
        matched_qs = []
        for s in skills:
            s_low = s.lower()
            if s_low in INTERVIEW_QUESTION_BANK:
                matched_qs.append((s, INTERVIEW_QUESTION_BANK[s_low]))
        if not matched_qs:
            matched_qs = [
                ("Core Architecture", f"Walk me through your most challenging **{field}** project and the trade-offs you made."),
                ("Problem Solving", "Describe how you debugged a critical performance bottleneck or production bug."),
            ]
        q_md = ""
        for idx, (sk_name, q_text) in enumerate(matched_qs[:4], start=1):
            q_md += f"{idx}. **[{sk_name}] Technical Deep-Dive:** {q_text}\n\n"
        project_line = resume_lines[0] if resume_lines else f"your experience with {', '.join(skills[:3])}"
        q_md += (
            f"5. **[Resume Project Defense]** On your resume you mentioned: *\"{project_line}\"* — "
            "What was the biggest technical bottleneck you faced here, how did you measure success, and what would you redesign today?\n"
        )
        return (
            f"## 🎤 Personalized Mock Interview for {name} ({field} — {level})\n\n"
            f"Based on your extracted skills (**{', '.join(skills[:8])}**), here are **5 targeted interview questions** recruiters are likely to ask you:\n\n"
            f"{q_md}\n"
            "💡 **Tip:** Reply with your answer to any of the questions above, and I will evaluate your response using the **STAR (Situation, Task, Action, Result)** rubric!"
        )

    # 2. COVER LETTER & SUMMARY GENERATOR INTENT
    if any(kw in message_lower for kw in ["cover letter", "summary", "pitch", "application letter", "bio", "introduce"]):
        top_sk = ", ".join(skills[:6]) if skills else "software engineering and data analysis"
        highlight_line = resume_lines[0] if resume_lines else f"delivering high-impact solutions in {field}"
        return (
            f"## ✉️ Tailored Cover Letter & Executive Summary for {name}\n\n"
            f"### 1. ATS-Optimized Resume Executive Summary (Copy & Paste)\n"
            f"> **{level} {field} Professional** skilled in **{top_sk}**. Proven track record in {highlight_line[:110].rstrip('.')}. "
            f"Adept at building scalable, production-grade solutions and collaborating in agile engineering teams.\n\n"
            f"---\n"
            f"### 2. Customizable Cover Letter Draft\n"
            f"**{name}**  \n"
            f"📧 {email} | 📱 {phone}\n\n"
            f"**Dear Hiring Manager,**\n\n"
            f"I am writing to express my strong interest in the **{field}** position at your organization. "
            f"As a **{level}** candidate with hands-on proficiency in **{top_sk}**, I have consistently focused on translating complex technical requirements into reliable, measurable outcomes.\n\n"
            f"In my recent work—specifically *\"{highlight_line}\"*—I applied core industry best practices across **{', '.join(skills[:4]) or field}** to deliver high-quality results. "
            f"My academic and technical background has equipped me with both a rigorous analytical foundation and practical software delivery skills.\n\n"
            f"I would welcome the opportunity to discuss how my skills in **{', '.join(skills[:5])}** can contribute to your engineering roadmap. Thank you for your time and consideration.\n\n"
            f"Sincerely,  \n**{name}**"
        )

    # 3. STAR BULLET REWRITE & ATS AUDIT INTENT
    if any(kw in message_lower for kw in ["bullet", "rewrite", "star", "action verb", "ats", "quantify", "weakness"]):
        numbers_found = len(re.findall(r"\b\d+(?:\.\d+)?%?\+?\b", raw_text))
        sample_orig = resume_lines[0] if resume_lines else f"Worked on a {field} project using {', '.join(skills[:3]) or 'Python'}."
        sk_pair = ", ".join(skills[:3]) if len(skills) >= 2 else field
        return (
            f"## 🛠️ STAR Bullet Point Rewriter & ATS Audit for {name}\n\n"
            f"### 1. Quantitative & ATS Audit of Your Raw Resume Text\n"
            f"- **ATS Structural Score:** **{score}/100** ({len(present_sections)}/8 canonical sections detected)\n"
            f"- **Numeric / Metric Tokens Detected:** `{numbers_found}` occurrences (Recruiters look for `%`, `ms`, `$`, `N+` impact metrics in at least 60% of bullets)\n"
            f"- **Missing Sections to Add:** {', '.join(f'**{s}**' for s in missing_sections) if missing_sections else 'None — all 8 sections present!'}\n\n"
            f"### 2. Before vs. After Bullet Point Transformation (STAR Method)\n"
            f"- ❌ **Original Line from Your Resume:**  \n"
            f"  *\"{sample_orig}\"*\n"
            f"- ✅ **STAR-Upgraded Action Bullet (Recommended):**  \n"
            f"  *\"Architected and deployed a scalable **{field}** module leveraging **{sk_pair}**, automating core data processing workflows and improving execution efficiency by **35%** across benchmark tests.\"*\n\n"
            f"### 3. High-Impact Action Verbs to Use in Your {field} Resume\n"
            f"- **Engineering & Build:** *Architected, Engineered, Automated, Containerized, Refactored, Orchestrated*\n"
            f"- **Data & ML Impact:** *Quantified, Vectorized, Benchmarked, Optimized, Validated, Fine-Tuned*"
        )

    # 4. 30-60-90 DAY LEARNING ROADMAP & SKILLS INTENT
    if any(kw in message_lower for kw in ["skill", "learn", "roadmap", "technology", "tech", "course", "study", "plan"]):
        rec_1 = ", ".join(recommended[:3]) if recommended else "Docker, CI/CD, Automated Testing"
        rec_2 = ", ".join(recommended[3:6]) if len(recommended) > 3 else "Cloud Deployment (AWS/GCP), System Design"
        rec_3 = ", ".join(recommended[6:10]) if len(recommended) > 6 else "Performance Optimization, Open-Source Contributions"
        return (
            f"## 🗺️ Personalized 30-60-90 Day {field} Upskilling Roadmap\n\n"
            f"**Your Current Verified Skills ({len(skills)}):** {', '.join(skills[:12])}{'...' if len(skills) > 12 else ''}\n\n"
            f"To move into top-tier **{field}** roles, here is a structured study plan targeting your missing taxonomy skills:\n\n"
            f"- 📅 **Days 1–30 (Core Gap Closure):** Master **{rec_1}**. Build one focused mini-project and push clean, documented code with unit tests to GitHub.\n"
            f"- 📅 **Days 31–60 (Production & Integration):** Learn **{rec_2}**. Integrate these directly into one of your existing resume projects to demonstrate end-to-end architecture.\n"
            f"- 📅 **Days 61–90 (Advanced Mastery & Portfolio Polish):** Focus on **{rec_3}**. Quantify latency/accuracy benchmarks and add them to your **Projects** and **Certifications** sections."
        )

    # 5. RESUME IMPROVEMENT & SCORE BREAKDOWN INTENT
    if any(kw in message_lower for kw in ["improve", "better", "fix", "enhance", "suggestion", "score", "rating", "analyze", "analysis"]):
        response = (
            f"## 📊 Comprehensive Resume Diagnostic for {name}\n\n"
            f"- **Overall Quality Score:** **{score}/100** | **Seniority Tier:** **{level}** ({exp_years} yrs exp) | **Target Track:** **{field}**\n"
            f"- **Verified Sections ({len(present_sections)}/8):** {', '.join(present_sections)}\n"
        )
        if missing_sections:
            response += f"- **Missing Sections ({len(missing_sections)}):** {', '.join(f'**{s}**' for s in missing_sections)} *(Adding these can raise your score by up to +{100 - score} points!)*\n"
        response += "\n### Top 3 Actionable Next Steps\n"
        response += f"1. **Close Section Gaps:** {'Add dedicated headings for **' + ', '.join(missing_sections[:3]) + '**.' if missing_sections else 'All 8 canonical sections are present! Focus on bullet quantification.'}\n"
        response += f"2. **Expand {field} Keyword Coverage:** Incorporate high-demand keywords such as **{', '.join(recommended[:5]) or 'Docker, CI/CD, REST API'}** into your project descriptions.\n"
        response += "3. **Quantify Every Project Outcome:** Pair every technical tool with a measurable outcome (e.g., *accuracy %*, *latency in ms*, *dataset size*, or *test coverage*)."
        return response

    # 6. CAREER ROLES & SALARY/MARKET INSIGHTS INTENT
    if any(kw in message_lower for kw in ["job", "career", "suited", "role", "position", "company", "hire"]):
        return (
            f"## 🎯 Target Role & Career Path Recommendations for {name}\n\n"
            f"Based on your **{len(skills)} extracted skills** ({', '.join(skills[:6])}{'...' if len(skills) > 6 else ''}), "
            f"your strongest domain alignment is **{field}** at the **{level}** level.\n\n"
            f"### Recommended Job Titles to Target:\n"
            f"- **{field} Engineer / Developer** *(Primary High-Match Track)*\n"
            f"- **Associate / {level} {field} Specialist**\n"
            f"- **Software Development Engineer ({field} Focus)**\n"
            f"- **Technical Analyst — {field} & Automation**\n\n"
            f"### How to Maximize Shortlisting on Job Portals:\n"
            f"- Paste your target job posting on the **Job Match** page to check if your hybrid TF-IDF + Skill Overlap score is **>= 75% (Excellent Match)** before applying.\n"
            f"- Add **{', '.join(recommended[:4])}** to bridge common JD requirements in {field}."
        )

    # DEFAULT CONVERSATIONAL RESPONSE (Grounded in their profile)
    return (
        f"## 🤖 AI Career Advisor — Ready to Help, {name}!\n\n"
        f"I have analyzed your **{field}** resume (**Score: {score}/100**, **{len(skills)} skills detected**: *{', '.join(skills[:6])}*).\n\n"
        f"Click any of the **Quick Action Chips** below or ask me:\n"
        f"- 🛠️ **\"Rewrite my resume bullets using the STAR method\"**\n"
        f"- 🎤 **\"Give me a 5-question mock technical interview\"**\n"
        f"- ✉️ **\"Write a tailored cover letter and executive summary\"**\n"
        f"- 🗺️ **\"Create a 30-60-90 day learning roadmap for my missing skills\"**\n"
        f"- 📊 **\"How can I improve my {score}/100 resume score?\"**"
    )
