"""
Unit tests for AI infrastructure components.
Tests for resume parser, ATS scorer, matching engine, and embedding engine.
"""
import pytest
from unittest.mock import patch, MagicMock

from app.infrastructure.ai.resume_parser import (
    parse_resume,
    _extract_email,
    _extract_phone,
    _extract_linkedin,
    _extract_github,
    _extract_skills,
    _calculate_total_experience,
    _parse_duration_years,
)
from app.infrastructure.ai.ats_scorer import calculate_ats_score
from app.infrastructure.ai.matching_engine import (
    calculate_match_score,
    _calculate_skill_score,
    _calculate_experience_score,
    _calculate_education_score,
)


# ─── Sample Resume Text ────────────────────────────────────────────────────────

SAMPLE_RESUME_TEXT = """
John Developer
john.developer@email.com | +1 (555) 123-4567 | San Francisco, CA
linkedin.com/in/johndeveloper | github.com/johndeveloper

PROFESSIONAL SUMMARY
Senior Software Engineer with 7 years of experience building scalable backend systems
using Python, FastAPI, and PostgreSQL. Passionate about clean architecture and DevOps.

WORK EXPERIENCE

Senior Backend Engineer | TechCorp Inc | Jan 2020 – Present
- Designed and implemented microservices using Python and FastAPI
- Optimized PostgreSQL queries reducing response time by 40%
- Led migration to Docker/Kubernetes infrastructure

Backend Engineer | StartupXYZ | Mar 2018 – Dec 2019
- Developed REST APIs using Django and Python
- Implemented Redis caching layer for improved performance
- Collaborated with frontend team on GraphQL integration

Junior Developer | WebAgency | Jun 2017 – Feb 2018
- Built web applications using Python and JavaScript
- Maintained existing codebases and fixed bugs

EDUCATION
Bachelor of Science in Computer Science
State University | 2017 | GPA: 3.8

SKILLS
Technical: Python, FastAPI, Django, PostgreSQL, Redis, Docker, Kubernetes, AWS, Git
Soft: Leadership, Communication, Problem Solving

CERTIFICATIONS
AWS Certified Solutions Architect – Associate | 2021
"""


class TestEmailExtraction:
    """Tests for email extraction."""

    def test_simple_email(self):
        assert _extract_email("Contact: john@example.com") == "john@example.com"

    def test_email_with_special_chars(self):
        assert _extract_email("john.doe+tag@company.co.uk") == "john.doe+tag@company.co.uk"

    def test_no_email(self):
        assert _extract_email("No email here") is None

    def test_email_case_insensitive(self):
        result = _extract_email("John.DOE@EXAMPLE.COM")
        assert result is not None
        assert "@" in result


class TestPhoneExtraction:
    """Tests for phone number extraction."""

    def test_us_format(self):
        result = _extract_phone("+1 (555) 123-4567")
        assert result is not None

    def test_plain_digits(self):
        result = _extract_phone("Phone: 5551234567")
        assert result is not None

    def test_no_phone(self):
        result = _extract_phone("No phone number here")
        assert result is None


class TestLinkedInExtraction:
    """Tests for LinkedIn URL extraction."""

    def test_full_url(self):
        result = _extract_linkedin("See my profile: linkedin.com/in/johndoe")
        assert result == "https://linkedin.com/in/johndoe"

    def test_no_linkedin(self):
        result = _extract_linkedin("No LinkedIn profile")
        assert result is None


class TestGitHubExtraction:
    """Tests for GitHub URL extraction."""

    def test_github_url(self):
        result = _extract_github("Code at github.com/johndoe")
        assert result == "https://github.com/johndoe"


class TestSkillsExtraction:
    """Tests for skills extraction."""

    def test_python_detected(self):
        result = _extract_skills("Python expert with Django experience", {})
        assert any("python" in s.lower() for s in result.get("technical", []))

    def test_multiple_skills(self):
        result = _extract_skills("Python, JavaScript, React, Docker", {})
        technical = [s.lower() for s in result.get("technical", [])]
        assert "python" in technical or "javascript" in technical

    def test_empty_text(self):
        result = _extract_skills("", {})
        assert isinstance(result, dict)
        assert "technical" in result


class TestExperienceCalculation:
    """Tests for experience duration calculation."""

    def test_date_range_years(self):
        years = _parse_duration_years("Jan 2020 – Jan 2022")
        assert abs(years - 2.0) < 0.5

    def test_present_date(self):
        years = _parse_duration_years("Jan 2022 – Present")
        assert years > 0

    def test_single_year(self):
        years = _parse_duration_years("2020-2021")
        assert years > 0


class TestResumeParser:
    """Integration tests for full resume parsing."""

    @patch("app.infrastructure.ai.resume_parser._load_spacy_model")
    def test_parse_full_resume(self, mock_spacy):
        """Test parsing a complete resume."""
        # Mock spaCy to avoid loading the model in tests
        mock_nlp = MagicMock()
        mock_doc = MagicMock()
        mock_ent = MagicMock()
        mock_ent.label_ = "PERSON"
        mock_ent.text = "John Developer"
        mock_doc.ents = [mock_ent]
        mock_nlp.return_value = mock_doc
        mock_spacy.return_value = mock_nlp

        result = parse_resume(SAMPLE_RESUME_TEXT)

        assert result.email == "john.developer@email.com"
        assert result.phone is not None
        assert result.linkedin_url == "https://linkedin.com/in/johndeveloper"
        assert result.github_url == "https://github.com/johndeveloper"

    def test_parse_empty_text(self):
        """Parsing empty text returns empty result."""
        result = parse_resume("")
        assert result.email is None
        assert result.candidate_name is None

    def test_total_experience_calculated(self):
        """Total experience is calculated from experience entries."""
        experience = [
            {"years": 2.5, "title": "Engineer"},
            {"years": 1.0, "title": "Junior"},
        ]
        total = _calculate_total_experience(experience)
        assert abs(total - 3.5) < 0.1


class TestATSScorer:
    """Tests for ATS score calculation."""

    def test_full_resume_high_score(self):
        """A complete resume should get a high ATS score."""
        result = calculate_ats_score(SAMPLE_RESUME_TEXT)
        assert result.ats_score > 50  # Should score reasonably well

    def test_empty_resume_zero_score(self):
        """Empty resume should get zero ATS score."""
        result = calculate_ats_score("")
        assert result.ats_score == 0.0

    def test_sections_detected(self):
        """Should detect sections present in the resume."""
        result = calculate_ats_score(SAMPLE_RESUME_TEXT)
        assert len(result.sections_found) > 0

    def test_suggestions_generated(self):
        """Should generate suggestions for incomplete resume."""
        minimal_text = "John Doe\nSoftware Engineer"
        result = calculate_ats_score(minimal_text)
        assert len(result.suggestions) > 0

    def test_score_range(self):
        """ATS score should always be between 0 and 100."""
        result = calculate_ats_score(SAMPLE_RESUME_TEXT)
        assert 0 <= result.ats_score <= 100


class TestMatchingEngine:
    """Tests for match score calculation."""

    def _mock_embedding(self, size=384):
        """Generate a mock normalized embedding vector."""
        import numpy as np
        vec = np.random.randn(size)
        vec = vec / np.linalg.norm(vec)
        return vec.tolist()

    def test_skill_match_perfect(self):
        """Perfect skill match should score 100."""
        resume = {"skills": {"technical": ["Python", "FastAPI", "PostgreSQL"]}}
        job = {"required_skills": ["Python", "FastAPI", "PostgreSQL"], "preferred_skills": []}
        score, matches, missing = _calculate_skill_score(resume, job)
        assert score >= 90

    def test_skill_match_none(self):
        """No skill overlap should score low."""
        resume = {"skills": {"technical": ["Java", "Spring"]}}
        job = {"required_skills": ["Python", "FastAPI"], "preferred_skills": []}
        score, matches, missing = _calculate_skill_score(resume, job)
        assert score < 30

    def test_experience_match_exact(self):
        """Exact experience match should score 100."""
        resume = {"total_experience_years": 5.0}
        job = {"min_experience_years": 3.0, "max_experience_years": 7.0, "experience_level": ""}
        score, details = _calculate_experience_score(resume, job)
        assert score == 100.0

    def test_experience_underqualified(self):
        """Under-qualified candidate should score lower."""
        resume = {"total_experience_years": 1.0}
        job = {"min_experience_years": 5.0, "max_experience_years": 10.0, "experience_level": ""}
        score, details = _calculate_experience_score(resume, job)
        assert score < 60

    def test_education_match(self):
        """Matching education level should score 100."""
        resume = {"highest_education_level": "BACHELOR", "education": []}
        job = {"required_education": "Bachelor's"}
        score, details = _calculate_education_score(resume, job)
        assert score == 100.0

    def test_full_match_calculation(self):
        """Full match calculation returns proper structure."""
        resume_parsed = {
            "skills": {"technical": ["Python", "FastAPI", "Docker"]},
            "experience": [{"years": 5, "title": "Engineer"}],
            "education": [{"degree": "BACHELOR", "institution": "MIT"}],
            "total_experience_years": 5.0,
            "highest_education_level": "BACHELOR",
            "summary": "Experienced Python developer",
        }
        job = {
            "title": "Backend Engineer",
            "description": "Python and FastAPI required",
            "required_skills": ["Python", "FastAPI"],
            "preferred_skills": ["Docker"],
            "min_experience_years": 3.0,
            "experience_level": "mid",
            "required_education": "Bachelor's",
        }

        embedding = self._mock_embedding()
        result = calculate_match_score(resume_parsed, embedding, job, embedding)

        assert 0 <= result.overall_score <= 100
        assert 0 <= result.semantic_score <= 100
        assert 0 <= result.skill_score <= 100
        assert 0 <= result.experience_score <= 100
        assert 0 <= result.education_score <= 100
        assert isinstance(result.skill_matches, list)
        assert isinstance(result.missing_skills, list)
