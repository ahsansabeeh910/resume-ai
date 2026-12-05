import unittest

from services.job_matcher import analyze_job_match


class JobMatcherTests(unittest.TestCase):
    def test_matching_skills_raise_the_score(self):
        result = analyze_job_match(
            "Python developer with FastAPI, SQL, Docker, and React experience.",
            "Seeking a Python developer with FastAPI, SQL, and Docker.",
        )

        self.assertGreater(result["overall_score"], 40)
        self.assertIn("Python", result["matching_skills"])

    def test_empty_job_skill_list_is_handled(self):
        result = analyze_job_match("Python developer", "A motivated teammate is required.")

        self.assertEqual(result["skill_overlap_score"], 0)
        self.assertGreaterEqual(result["overall_score"], 0)
