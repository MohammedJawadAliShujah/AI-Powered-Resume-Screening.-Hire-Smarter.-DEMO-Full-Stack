"""
Matching Engine.
Calculates multi-dimensional match scores between a resume and a job description.

Weights (configurable via settings):
  Semantic Similarity:  40%
  Skill Match:          30%
  Experience Match:     20%
  Education Match:      10%

Returns composite score 0-100 plus per-dimension breakdowns.
"""
import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from app.core.config import settings
from app.infrastructure.ai.embedding_engine import cosine_similarity

logger = logging.getLogger(__name__)

EDUCATION_HIERARCHY = {
    "phd": 6, "ph.d": 6, "doctorate": 6,
    "master": 5, "m.sc": 5, "m.s": 5, "mba": 5, "m.tech": 5, "mtech": 5, "m.e": 5,
    "bachelor": 4, "b.sc": 4, "b.s": 4, "b.tech": 4, "btech": 4, "be": 4, "b.e": 4,
    "associate": 3,
    "diploma": 2,
    "high school": 1, "secondary": 1,
}

EXPERIENCE_LEVEL_YEARS = {
    "entry": (0, 2),
    "junior": (1, 3),
    "mid": (3, 6),
    "senior": (6, 12),
    "lead": (8, float("inf")),
    "principal": (10, float("inf")),
    "staff": (8, float("inf")),
    "director": (10, float("inf")),
}


@dataclass
class MatchScoreResult:
    """Complete matching result with all dimension scores."""
    overall_score: float
    semantic_score: float
    skill_score: float
    experience_score: float
    education_score: float
    skill_matches: list = field(default_factory=list)
    missing_skills: list = field(default_factory=list)
    matching_details: dict = field(default_factory=dict)


def calculate_match_score(
    resume_parsed: dict,
    resume_embedding: list[float],
    job: dict,
    job_embedding: list[float],
) -> MatchScoreResult:
    """
    Calculate comprehensive match score between a resume and a job.
    
    Args:
        resume_parsed: Parsed resume data dict (from ParsedResumeData)
        resume_embedding: Resume embedding vector
        job: Job dict with required_skills, min_experience_years, required_education, etc.
        job_embedding: Job embedding vector
    
    Returns:
        MatchScoreResult with all score dimensions
    """
    # 1. Semantic similarity (cosine similarity of embeddings)
    semantic_score = _calculate_semantic_score(resume_embedding, job_embedding)

    # 2. Skill match score
    skill_score, skill_matches, missing_skills = _calculate_skill_score(resume_parsed, job)

    # 3. Experience match score
    experience_score, exp_details = _calculate_experience_score(resume_parsed, job)

    # 4. Education match score
    education_score, edu_details = _calculate_education_score(resume_parsed, job)

    # Weighted composite score
    overall_score = (
        semantic_score * settings.SEMANTIC_WEIGHT
        + skill_score * settings.SKILL_WEIGHT
        + experience_score * settings.EXPERIENCE_WEIGHT
        + education_score * settings.EDUCATION_WEIGHT
    )
    overall_score = max(0.0, min(100.0, overall_score))

    return MatchScoreResult(
        overall_score=round(overall_score, 1),
        semantic_score=round(semantic_score, 1),
        skill_score=round(skill_score, 1),
        experience_score=round(experience_score, 1),
        education_score=round(education_score, 1),
        skill_matches=skill_matches,
        missing_skills=missing_skills,
        matching_details={
            "experience": exp_details,
            "education": edu_details,
            "weights": {
                "semantic": settings.SEMANTIC_WEIGHT,
                "skill": settings.SKILL_WEIGHT,
                "experience": settings.EXPERIENCE_WEIGHT,
                "education": settings.EDUCATION_WEIGHT,
            },
        },
    )


def _calculate_semantic_score(
    resume_embedding: list[float],
    job_embedding: list[float],
) -> float:
    """Calculate semantic similarity as a 0-100 score."""
    if not resume_embedding or not job_embedding:
        return 0.0

    similarity = cosine_similarity(resume_embedding, job_embedding)
    # Convert 0-1 cosine similarity to 0-100 score
    # Apply a scaling: similarity of 0.5 → ~60, 0.7 → ~80, 0.9 → ~95
    # Using a soft mapping to spread scores more meaningfully
    score = (similarity ** 0.7) * 100
    return max(0.0, min(100.0, score))


def _calculate_skill_score(
    resume_parsed: dict,
    job: dict,
) -> tuple[float, list[str], list[str]]:
    """
    Calculate skill match score.
    
    Returns:
        (score 0-100, matched_skills list, missing_skills list)
    """
    # Get resume skills
    resume_skills_data = resume_parsed.get("skills", {})
    resume_skills = set()

    if isinstance(resume_skills_data, dict):
        for skill_list in resume_skills_data.values():
            if isinstance(skill_list, list):
                for s in skill_list:
                    resume_skills.add(s.lower().strip())
    elif isinstance(resume_skills_data, list):
        for s in resume_skills_data:
            resume_skills.add(str(s).lower().strip())

    # Get job required skills
    required_skills = job.get("required_skills", [])
    preferred_skills = job.get("preferred_skills", [])

    if isinstance(required_skills, str):
        required_skills = [s.strip() for s in required_skills.split(",")]
    if isinstance(preferred_skills, str):
        preferred_skills = [s.strip() for s in preferred_skills.split(",")]

    required_skills_lower = [s.lower().strip() for s in required_skills if s]
    preferred_skills_lower = [s.lower().strip() for s in preferred_skills if s]

    if not required_skills_lower and not preferred_skills_lower:
        # No skills specified — use keyword matching on job description
        return _skill_score_from_description(resume_skills, job.get("description", ""))

    # Match required skills (weight: 70%)
    required_matches = []
    required_missing = []

    for req_skill in required_skills_lower:
        # Direct match or substring match
        matched = any(
            req_skill in res_skill or res_skill in req_skill
            for res_skill in resume_skills
        )
        if matched:
            required_matches.append(req_skill)
        else:
            required_missing.append(req_skill)

    # Match preferred skills (weight: 30%)
    preferred_matches = []
    for pref_skill in preferred_skills_lower:
        matched = any(
            pref_skill in res_skill or res_skill in pref_skill
            for res_skill in resume_skills
        )
        if matched:
            preferred_matches.append(pref_skill)

    # Calculate score
    required_score = (
        len(required_matches) / max(len(required_skills_lower), 1)
    ) * 100

    preferred_score = (
        len(preferred_matches) / max(len(preferred_skills_lower), 1)
    ) * 100 if preferred_skills_lower else required_score

    # Blend: 70% required + 30% preferred
    skill_score = required_score * 0.70 + preferred_score * 0.30

    all_matches = list(set(required_matches + preferred_matches))
    return round(skill_score, 1), all_matches, required_missing


def _skill_score_from_description(resume_skills: set, description: str) -> tuple:
    """Fallback skill scoring using job description text."""
    if not description:
        return 50.0, [], []  # Neutral score if no description

    desc_lower = description.lower()
    matched = [s for s in resume_skills if len(s) > 2 and s in desc_lower]

    # Normalize by description word count
    desc_words = len(desc_lower.split())
    score = min(100.0, len(matched) * 5)  # 5 pts per matched skill, cap at 100
    return round(score, 1), matched, []


def _calculate_experience_score(
    resume_parsed: dict,
    job: dict,
) -> tuple[float, dict]:
    """
    Calculate experience match score.
    
    Returns:
        (score 0-100, details dict)
    """
    candidate_years = resume_parsed.get("total_experience_years", 0) or 0

    # Get job experience requirements
    min_years = job.get("min_experience_years") or 0
    max_years = job.get("max_experience_years") or float("inf")
    experience_level = (job.get("experience_level") or "").lower()

    # Use experience level as a proxy for years if explicit years not set
    if min_years == 0 and experience_level in EXPERIENCE_LEVEL_YEARS:
        min_years, max_years = EXPERIENCE_LEVEL_YEARS[experience_level]

    # No requirements specified → neutral score
    if min_years == 0 and max_years == float("inf"):
        return 70.0, {"reason": "No specific experience requirements", "candidate_years": candidate_years}

    details = {
        "candidate_years": round(candidate_years, 1),
        "required_min": min_years,
        "required_max": max_years if max_years != float("inf") else "any",
    }

    if candidate_years >= min_years:
        # Within or exceeds range
        if max_years == float("inf") or candidate_years <= max_years:
            # Perfect fit
            score = 100.0
            details["result"] = "Perfect experience match"
        else:
            # Overqualified — slight deduction
            excess = candidate_years - max_years
            score = max(70.0, 100.0 - excess * 3)
            details["result"] = f"Overqualified by {excess:.1f} years"
    else:
        # Under-qualified
        deficit = min_years - candidate_years
        score = max(0.0, 100.0 - deficit * 12)
        details["result"] = f"Under-qualified by {deficit:.1f} years"

    return round(score, 1), details


def _calculate_education_score(
    resume_parsed: dict,
    job: dict,
) -> tuple[float, dict]:
    """
    Calculate education match score.
    
    Returns:
        (score 0-100, details dict)
    """
    # Get required education level
    required_edu = (job.get("required_education") or "").lower().strip()
    if not required_edu:
        return 70.0, {"reason": "No specific education requirement"}

    # Get candidate's highest education
    highest_edu = (resume_parsed.get("highest_education_level") or "").lower().strip()

    # Try to get from education list
    education_list = resume_parsed.get("education", [])
    if isinstance(education_list, list) and education_list and not highest_edu:
        for edu in education_list:
            degree = (edu.get("degree") or "").lower()
            if degree:
                highest_edu = degree
                break

    # Map to hierarchy levels
    required_level = _get_edu_level(required_edu)
    candidate_level = _get_edu_level(highest_edu)

    details = {
        "required": required_edu,
        "candidate": highest_edu or "Unknown",
        "required_level": required_level,
        "candidate_level": candidate_level,
    }

    if required_level == 0:
        # Can't determine required level
        return 70.0, {**details, "result": "Requirement unclear"}

    if candidate_level >= required_level:
        score = 100.0
        details["result"] = "Education requirement met"
    else:
        gap = required_level - candidate_level
        score = max(0.0, 100.0 - gap * 20)
        details["result"] = f"Education gap: {gap} levels below requirement"

    return round(score, 1), details


def _get_edu_level(edu_string: str) -> int:
    """Map education string to hierarchy level."""
    edu_lower = edu_string.lower()
    for key, level in sorted(EDUCATION_HIERARCHY.items(), key=lambda x: -x[1]):
        if key in edu_lower:
            return level
    return 0


def generate_match_summary(
    candidate_name: Optional[str],
    job_title: str,
    result: MatchScoreResult,
    total_experience: float,
    top_skills: list[str],
) -> str:
    """
    Generate a human-readable match summary for recruiters.
    
    Args:
        candidate_name: Candidate's full name
        job_title: The job position title
        result: Match score result
        total_experience: Total years of experience
        top_skills: List of key skills
    
    Returns:
        Formatted summary string
    """
    name = candidate_name or "The candidate"
    exp_str = f"{total_experience:.0f} years" if total_experience >= 1 else "less than 1 year"
    skills_str = ", ".join(top_skills[:5]) if top_skills else "various technologies"

    score_desc = (
        "an exceptional" if result.overall_score >= 90
        else "a strong" if result.overall_score >= 75
        else "a moderate" if result.overall_score >= 60
        else "a below-average"
    )

    missing_str = ""
    if result.missing_skills:
        missing_str = f" Missing required skills: {', '.join(result.missing_skills[:3])}."

    return (
        f"{name} has {exp_str} of professional experience, with expertise in {skills_str}. "
        f"They demonstrate {score_desc} match ({result.overall_score:.0f}/100) for the {job_title} position, "
        f"with a semantic alignment score of {result.semantic_score:.0f}/100 "
        f"and a skill match of {result.skill_score:.0f}/100.{missing_str}"
    )
