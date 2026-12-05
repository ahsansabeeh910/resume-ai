import tempfile
import unittest
import zipfile
from pathlib import Path

from services.interview_engine import evaluate_interview_answer, generate_interview_questions
from services.job_matcher import analyze_job_match, tailor_resume_for_job
from services.job_scraper import validate_public_http_url
from services.nlp_engine import compute_ats_diagnostics, extract_experience_years, redact_pii
from services.parser import extract_resume_document
from services.skill_extractor import extract_skills, predict_field


class UpgradeFeatureTests(unittest.TestCase):
    def test_modern_ai_skills_and_no_short_token_false_positives(self):
        # 'storage' contains 'rag', 'average' contains 'r' and 'rag', 'algorithm' contains 'go'
        noisy_text = "Managed average storage algorithms for general enterprise reporting."
        noisy_skills = {s.lower() for s in extract_skills(noisy_text)}
        self.assertNotIn("r", noisy_skills)
        self.assertNotIn("go", noisy_skills)
        self.assertNotIn("rag", noisy_skills)

        ai_text = "Built agentic AI pipelines with LangGraph, RAG, MCP, pgvector, SHAP, and FastAPI."
        ai_skills = extract_skills(ai_text)
        ai_lower = {s.lower() for s in ai_skills}
        self.assertIn("langgraph", ai_lower)
        self.assertIn("rag", ai_lower)
        self.assertIn("mcp", ai_lower)
        self.assertIn("pgvector", ai_lower)
        self.assertEqual(predict_field(ai_skills), "AI / LLM Engineering")

    def test_docx_document_extraction(self):
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body>'
            '<w:p><w:r><w:t>Jane Doe</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Skills: Python, FastAPI, LangGraph, Docker</w:t></w:r></w:p>'
            '</w:body></w:document>'
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "sample.docx"
            with zipfile.ZipFile(docx_path, "w") as zf:
                zf.writestr("word/document.xml", xml)

            text, pages, fmt = extract_resume_document(str(docx_path))
            self.assertEqual(fmt, "docx")
            self.assertGreaterEqual(pages, 1)
            self.assertIn("Jane Doe", text)
            self.assertIn("LangGraph", text)

    def test_date_range_experience_and_ats_diagnostics(self):
        resume = (
            "Aarav Sharma\nhttps://github.com/aarav | https://linkedin.com/in/aarav\n"
            "Work Experience\nSoftware Engineer (2021 - 2024)\n"
            "- Architected a FastAPI microservice reducing p95 latency by 42% for 50k users.\n"
            "- Responsible for writing unit tests and Docker pipelines.\n"
            "Education\nB.Tech Computer Science\n"
        )
        self.assertEqual(extract_experience_years(resume), 3.0)
        diag = compute_ats_diagnostics(resume, no_of_pages=1)
        self.assertGreaterEqual(diag["quantified_metrics_count"], 2)
        self.assertIn("Architected", diag["action_verbs_found"])
        self.assertIn("responsible for", diag["weak_phrases_found"])
        self.assertTrue(diag["has_github"])
        self.assertTrue(diag["has_linkedin"])

    def test_pii_redaction_masks_sensitive_fields(self):
        text = "Contact Tanmay Butta at tanmay@example.com or +91 9876543210 for Python roles."
        redacted = redact_pii(text, name="Tanmay Butta", email="tanmay@example.com", phone="+91 9876543210")
        self.assertNotIn("Tanmay Butta", redacted)
        self.assertNotIn("tanmay@example.com", redacted)
        self.assertNotIn("9876543210", redacted)
        self.assertIn("[CANDIDATE_NAME]", redacted)
        self.assertIn("[REDACTED_EMAIL]", redacted)

    def test_three_signal_job_matcher_shap_and_tailor(self):
        resume = "ML Engineer skilled in Python, PyTorch, Scikit-Learn, FastAPI, Docker, and SQL. Built NLP pipeline."
        jd = "Hiring ML Engineer with Python, PyTorch, FastAPI, Kubernetes, RAG, and Docker."
        res = analyze_job_match(resume, jd)
        self.assertGreater(res["semantic_score"], 20.0)
        self.assertGreater(res["overall_score"], 35.0)
        self.assertTrue(any(item["impact"] == "positive" for item in res["shap_explanation"]))
        self.assertTrue(any(item["impact"] == "negative" for item in res["shap_explanation"]))

        tailored = tailor_resume_for_job(resume, jd, candidate_name="Aarav")
        self.assertGreaterEqual(tailored["projected_score"], tailored["current_score"])
        self.assertEqual(len(tailored["bullet_rewrites"]), 3)

    def test_job_url_ssrf_guard_blocks_internal_hosts(self):
        for bad_url in [
            "http://localhost:8000/health",
            "http://127.0.0.1/admin",
            "http://169.254.169.254/latest/meta-data/",
            "ftp://example.com/job",
        ]:
            with self.assertRaises(ValueError):
                validate_public_http_url(bad_url)

    def test_scored_mock_interview_engine(self):
        qs = generate_interview_questions(
            skills=["Python", "FastAPI", "RAG", "Docker"],
            predicted_field="AI / LLM Engineering",
            raw_text="Built a hybrid RAG search engine using FastAPI and pgvector serving 20k queries/day.",
        )
        self.assertEqual(len(qs), 5)

        good_answer = (
            "In my project at college, our challenge was high hallucination rates in our RAG chatbot. "
            "My goal was to improve retrieval precision and latency. I architected a hybrid FastAPI and pgvector "
            "pipeline using Python and Docker, combining TF-IDF with dense embeddings and reranking. "
            "As a result, retrieval accuracy increased by 28% and p95 latency dropped to 140ms across 10k queries."
        )
        evaluation = evaluate_interview_answer(
            question=qs[0]["question"],
            topic=qs[0]["topic"],
            answer=good_answer,
            resume_skills=["Python", "FastAPI", "RAG", "Docker"],
        )
        self.assertGreaterEqual(evaluation["overall_score"], 70)
        self.assertTrue(evaluation["star_detected"]["result"])


if __name__ == "__main__":
    unittest.main()
