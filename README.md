<div align="center">

# ResumeAI — Explainable ATS, Semantic Job Matcher & AI Career Copilot

[![Live Demo](https://img.shields.io/badge/Live%20App-Vercel-000000.svg?logo=vercel&logoColor=white)](https://resume-ai-ruddy-zeta.vercel.app)
[![Agensi.io Skill](https://img.shields.io/badge/Agensi.io-Agent%20Skill%20(Free)-8b5cf6.svg)](https://www.agensi.io/skills/resume-ai)
[![API Docs](https://img.shields.io/badge/API%20Docs-Swagger%20UI-009688.svg?logo=fastapi&logoColor=white)](https://resume-ai-backend-jvxj.onrender.com/docs)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16.3-000000.svg?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React 19](https://img.shields.io/badge/React-19.2-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.5-F7931E.svg?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![spaCy](https://img.shields.io/badge/spaCy-3.8-09A3D5.svg?logo=spacy&logoColor=white)](https://spacy.io/)

**An end-to-end NLP & Machine Learning career platform that parses PDF/DOCX resumes with ATS X-Ray diagnostics, imports live job URLs, computes 3-signal semantic job alignment with SHAP Explainable AI, tailors STAR bullets, tracks applications on a Kanban board, and conducts scored mock interviews.**

### [Launch Live Web App →](https://resume-ai-ruddy-zeta.vercel.app) &nbsp;·&nbsp; [Try Free AI Agent Skill (Agensi.io) →](https://www.agensi.io/skills/resume-ai) &nbsp;·&nbsp; [Live API Docs →](https://resume-ai-backend-jvxj.onrender.com/docs)

![ResumeAI Architecture Infographic](assets/repo_infographic.jpg)

*Deployed full-stack in production: **Vercel** (Next.js 16 Frontend) · **Render Docker** (FastAPI + spaCy + scikit-learn API) · **Neon** (Serverless PostgreSQL)*

</div>

---

## Use Directly Inside Your AI Agent (No Server Setup)

Prefer running ResumeAI straight from **Claude Code, Cursor, Codex CLI, or Gemini CLI** without hosting Next.js or FastAPI?

- **Live Marketplace Listing:** **[Resume AI on Agensi.io (Free · Security Scanned)](https://www.agensi.io/skills/resume-ai)**
- **Creator Profile:** [Sabeeh Ahsan on Agensi.io](https://www.agensi.io/creators/sabeeh-ahsan)
- **Zero Buyer API Keys Required:** Connects your local `.pdf`/`.docx` ATS X-Ray, 3-signal SHAP matcher, and 4-axis STAR mock interviewer directly with live **Indeed**, **Google Jobs**, and **Y Combinator** job listings through Agensi MCP tools.

---

## Key Features

| Module | What It Does |
| :--- | :--- |
| **Multi-Format ATS X-Ray (`/analyze`)** | Parses **PDF** (`PDFMiner.six`) and **Word `.docx`** resumes, runs hybrid `spaCy` NER + regex entity extraction, estimates experience from both phrases and employment date ranges (`2021 - 2024`), audits quantified metrics, strong action verbs, passive clichés, and exposes the exact **raw plain-text stream** read by ATS parsers. |
| **Live Job-URL Importer (`/job-match`)** | Paste any public career portal URL (`Greenhouse`, `Lever`, `Ashby`, company sites) to scrape and clean job descriptions automatically via `POST /api/job-match/fetch-url`, protected by an SSRF network guard. |
| **3-Signal Semantic Matcher + SHAP XAI** | Combines **45% Lexical TF-IDF (`ngram_range=(1,2)`)** + **20% Semantic Alignment** (domain-cluster + subword character n-gram cosine) + **35% Exact Skill Overlap**, paired with **Shapley Additive Explanations ($\phi_i$)** showing which skills boosted (`+φ`) or penalized (`-φ`) your match score. |
| **AI Resume Tailoring Studio** | Generates a JD-specific ATS Executive Summary, 3 **Before → After STAR bullet rewrites**, a live **projected score lift simulator**, and 1-click `.md` export. |
| **Application Kanban Tracker (`/tracker`)** | Persistent 5-column Kanban board (**Saved → Applied → Interview → Offer → Rejected**) backed by SQLAlchemy with 1-click **"Save to Kanban"** straight from Job Match results. |
| **AI Coach & Scored Mock Interview (`/chat`)** | Switch between **Context-Grounded Career Chat** (Gemini LLM + rich offline NLP fallback + **Mask PII** privacy toggle) and **Scored Mock Interview Mode** (5 resume-grounded questions, Web Speech API **Voice Dictation**, and a **4-Axis STAR Rubric Scorecard**). |
| **Personal Analytics Dashboard (`/dashboard`)** | Interactive Recharts visualizations (Skill Radar, Top Skills Bar Chart, Career Track Distribution, and Section Completeness). |

---

## System Architecture

```mermaid
flowchart LR
    U[User Browser<br/>Next.js 16 + React 19] -->|HTTPS JSON + X-Resume-Token| API[FastAPI API Gateway<br/>CORS + SlidingWindowRateLimiter]
    API --> P[Document Parser<br/>PDFMiner.six + DOCX XML]
    API --> NLP[Hybrid NLP Engine<br/>spaCy NER + Regex + ATS X-Ray]
    API --> SK[Skill Taxonomy<br/>2026 AI/SWE/Cloud Skills]
    API --> JM[3-Signal Job Matcher<br/>TF-IDF + Semantic + SHAP XAI]
    API --> AI[AI Coach & Interviewer<br/>Gemini SDK + PII Redaction + STAR Scorer]
    API --> DB[(SQLAlchemy ORM<br/>SQLite / PostgreSQL)]
```

<details>
<summary><strong>View Detailed 3-Tier Architecture Diagram</strong></summary>
<br/>

![Three-Tier System Architecture](assets/system_architecture.png)

</details>

---

## Machine Learning & Explainable AI (SHAP)

### 3-Signal Hybrid Job Match Formulation

For a candidate resume $T_R$ and target job description $T_J$, ResumeAI computes:

$$S_{\text{overall}} = 0.45 \cdot S_{\text{tfidf}} + 0.20 \cdot S_{\text{semantic}} + 0.35 \cdot S_{\text{skill}}$$

- **$S_{\text{tfidf}}$**: Unigram + bigram TF-IDF cosine similarity (`max_features=5000`, English stop words removed).
- **$S_{\text{semantic}}$**: Blended 7-domain conceptual cluster cosine similarity + subword character n-gram (`3..5`) cosine similarity.
- **$S_{\text{skill}}$**: Exact boundary-safe taxonomic overlap $\frac{|S_J \cap S_R|}{|S_J|} \times 100$.
- **Additive SHAP Attribution ($\phi_i$)**: Every required JD skill $s_i \in S_J$ receives an exact Shapley contribution—positive $+\phi_i$ when matched (skill overlap weight + TF-IDF inner product) and negative $-\phi_i$ counterfactual gap penalty when missing.

### Benchmark Evaluation Visuals

| Cross-Domain Matching Heatmap | Career Track Classification & Extraction |
| :---: | :---: |
| ![Cross-Domain Job Match Heatmap](assets/job_match_heatmap.png) | ![Career Field Classification Matrix](assets/field_evaluation.png) |

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 16.3, React 19.2, TypeScript 5, Tailwind CSS 4, Framer Motion, Recharts, Lucide React, React Dropzone |
| **Backend API** | Python 3.11+, FastAPI 0.128, Uvicorn ASGI, Pydantic v2, httpx |
| **NLP & ML** | spaCy (`en_core_web_sm`), scikit-learn (`TfidfVectorizer`, `cosine_similarity`), PDFMiner.six, Custom Additive SHAP |
| **Generative AI** | Google Gemini API (`google-genai` SDK) + Deterministic Offline Multi-Intent NLP Fallback |
| **Database** | SQLAlchemy 2.0 ORM — SQLite (zero-config local dev) / PostgreSQL via `psycopg` (production) |
| **Security** | 43-char opaque `X-Resume-Token`, PII Redaction (`mask_pii`), SSRF URL Guard, `SlidingWindowRateLimiter`, Explicit CORS |

---

## Quick Start (Local Development)

### Prerequisites
- **Python 3.11+**
- **Node.js 22+** and **npm**

### 1. Clone the Repository
```bash
git clone https://github.com/ahsansabeeh910/resume-ai.git
cd resume-ai
```

### 2. Backend Setup (Terminal 1)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m spacy download en_core_web_sm
Copy-Item .env.example .env
uvicorn main:app --reload --port 8000
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env
uvicorn main:app --reload --port 8000
```

> **Note on API Keys:** Leave `DATABASE_URL` commented out in `backend/.env` to use local SQLite automatically. Adding a free `GEMINI_API_KEY` from Google AI Studio enables live Gemini responses; leaving it blank automatically runs the built-in offline NLP Career Advisor with zero setup.

### 3. Frontend Setup (Terminal 2)

```bash
cd frontend
cp .env.example .env   # PowerShell: Copy-Item .env.example .env
npm install
npm run dev
```

Open **[http://localhost:3000](http://localhost:3000)** in your browser (Swagger API docs at **[http://localhost:8000/docs](http://localhost:8000/docs)**).

---

## REST API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/api/resume/upload` | Upload PDF/DOCX resume → NLP extraction, ATS X-Ray diagnostics, and private `access_token` |
| `GET` / `DELETE` | `/api/resume/{resume_id}` | Fetch or cascade-delete a token-owned resume, chat history, and tracked jobs |
| `POST` | `/api/job-match` | Compute 3-signal match score, skill gaps, and SHAP ($\phi_i$) attributions |
| `POST` | `/api/job-match/fetch-url` | Safely fetch and extract job description text from a public job posting URL |
| `POST` | `/api/job-match/tailor` | Generate tailored ATS summary, STAR bullet rewrites, and simulated score lift |
| `GET` / `POST` | `/api/tracker` | List or create Kanban job applications for the active resume session |
| `PATCH` / `DELETE` | `/api/tracker/{app_id}` | Move application across Kanban stages or delete |
| `POST` | `/api/chat` | Context-grounded AI career chat with optional `mask_pii: true` privacy redaction |
| `POST` | `/api/interview/questions` | Generate 5 resume-grounded technical, project, and system design questions |
| `POST` | `/api/interview/evaluate` | Score a candidate's mock interview answer on the 4-axis STAR Rubric (`0–100`) |
| `GET` | `/api/dashboard/stats` | Personal resume analytics summary |

---

## Running Quality Checks & Tests

```bash
# Backend unit test suite (10 unit tests covering NLP, DOCX, SSRF, 3-signal matcher, SHAP, PII, Interviewer)
cd backend
python -m unittest discover -s tests -v

# Frontend linting & production build
cd frontend
npm run lint
npm run build
```

---

## Security & Privacy

This repository follows strict secret-hygiene practices:
- `.env`, `.env.*`, `*.db`, `*.sqlite*`, `.venv/`, `node_modules/`, and `uploads/` are permanently excluded via [`.gitignore`](.gitignore).
- Never commit API keys or personal resume files. See [`SECURITY.md`](SECURITY.md) for the complete threat model and PII redaction design.

---

## License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for full terms.

Copyright © 2026 **Sabeeh Ahsan** ([@ahsansabeeh910](https://github.com/ahsansabeeh910))
