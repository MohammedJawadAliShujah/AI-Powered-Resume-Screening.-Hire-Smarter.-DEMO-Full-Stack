"""
ATS Score Engine.
Evaluates resume quality from an Applicant Tracking System perspective:
- Completeness: Are all important sections present?
- Keyword density: How well do keywords appear throughout the resume?
- Readability: Is the text well-structured and readable?
- Formatting quality: Clean sections, no excessive special chars
- Section detection: Which standard sections are found/missing?

Returns a score 0-100 with actionable suggestions.
"""
import logging
import re
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

# Sections that are important for ATS parsing
CRITICAL_SECTIONS = {
    "contact": {
        "weight": 15,
        "indicators": ["email", "phone", "@", "linkedin"],
        "suggestion": "Ensure your contact information (email, phone, LinkedIn) is prominently displayed at the top.",
    },
    "summary": {
        "weight": 10,
        "indicators": ["summary", "objective", "profile", "about"],
        "suggestion": "Add a professional summary section that highlights your key qualifications and career goals.",
    },
    "experience": {
        "weight": 25,
        "indicators": ["experience", "employment", "work history", "career"],
        "suggestion": "Include a detailed work experience section with job titles, companies, dates, and achievements.",
    },
    "skills": {
        "weight": 20,
        "indicators": ["skills", "technical skills", "competencies", "expertise"],
        "suggestion": "Add a dedicated skills section listing your technical and professional competencies.",
    },
    "education": {
        "weight": 15,
        "indicators": ["education", "academic", "degree", "university", "college"],
        "suggestion": "Include your educational background with degree, institution, and graduation year.",
    },
    "certifications": {
        "weight": 8,
        "indicators": ["certification", "certificate", "certified", "license"],
        "suggestion": "Add a certifications section to showcase your professional credentials.",
    },
    "projects": {
        "weight": 7,
        "indicators": ["project", "portfolio", "built", "developed"],
        "suggestion": "Include a projects section to demonstrate practical experience and skills.",
    },
}

# Keywords that ATS systems commonly look for
ATS_FRIENDLY_KEYWORDS = [
    "responsible for", "led", "managed", "developed", "implemented",
    "designed", "architected", "improved", "increased", "reduced",
    "achieved", "delivered", "collaborated", "coordinated", "analyzed",
    "optimized", "automated", "deployed", "maintained", "supported",
]

# Patterns that hurt ATS scores
ATS_BAD_PATTERNS = [
    r'[★☆✓✗✔✘]',  # special unicode chars
    r'[\u2600-\u26FF]',  # misc symbols
    r'[\u2700-\u27BF]',  # dingbats
    r'\|{2,}',  # tables made with pipes
    r'_{5,}',  # long underscores (decorative)
    r'={5,}',  # long equals (decorative)
]


@dataclass
class ATSScoreResult:
    """Result of ATS score analysis."""
    ats_score: float
    completeness_score: float
    keyword_density: float
    readability_score: float
    formatting_score: float
    sections_found: list = field(default_factory=list)
    sections_missing: list = field(default_factory=list)
    suggestions: list = field(default_factory=list)
    keyword_matches: list = field(default_factory=list)


def calculate_ats_score(
    raw_text: str,
    parsed_data: Optional[dict] = None,
) -> ATSScoreResult:
    """
    Calculate a comprehensive ATS score for a resume.
    
    Args:
        raw_text: Raw text extracted from the resume
        parsed_data: Optional pre-parsed resume data dict
    
    Returns:
        ATSScoreResult with detailed scores and suggestions
    """
    if not raw_text or not raw_text.strip():
        return ATSScoreResult(
            ats_score=0.0,
            completeness_score=0.0,
            keyword_density=0.0,
            readability_score=0.0,
            formatting_score=0.0,
            suggestions=["Resume appears to be empty or could not be read."],
        )

    text_lower = raw_text.lower()
    suggestions = []

    # 1. Section completeness analysis
    completeness_score, sections_found, sections_missing, section_suggestions = (
        _analyze_sections(text_lower, parsed_data)
    )
    suggestions.extend(section_suggestions)

    # 2. Keyword density analysis
    keyword_density, keyword_matches = _analyze_keywords(raw_text)
    if keyword_density < 0.3:
        suggestions.append(
            "Use more action verbs (e.g., 'developed', 'led', 'implemented') to describe your achievements."
        )

    # 3. Readability analysis
    readability_score = _analyze_readability(raw_text)
    if readability_score < 0.6:
        suggestions.append(
            "Improve formatting: use clear sections, consistent bullet points, and avoid overly complex sentences."
        )

    # 4. Formatting quality analysis
    formatting_score, format_suggestions = _analyze_formatting(raw_text)
    suggestions.extend(format_suggestions)

    # 5. Length check
    word_count = len(raw_text.split())
    if word_count < 200:
        suggestions.append(
            "Your resume appears too short. Aim for at least 400-600 words with detailed descriptions."
        )
    elif word_count > 1500:
        suggestions.append(
            "Consider condensing your resume. Most ATS systems prefer 1-2 pages (600-900 words)."
        )

    # 6. Email/phone check
    if parsed_data:
        if not parsed_data.get("email"):
            suggestions.append("Add your email address to ensure recruiters can contact you.")
        if not parsed_data.get("phone"):
            suggestions.append("Add your phone number for recruiter contact.")

    # Calculate weighted overall ATS score
    ats_score = (
        completeness_score * 0.40
        + keyword_density * 100 * 0.25
        + readability_score * 100 * 0.20
        + formatting_score * 100 * 0.15
    )
    ats_score = max(0.0, min(100.0, ats_score))

    # Cap suggestions at 6
    suggestions = _deduplicate(suggestions)[:6]

    return ATSScoreResult(
        ats_score=round(ats_score, 1),
        completeness_score=round(completeness_score, 1),
        keyword_density=round(keyword_density, 3),
        readability_score=round(readability_score, 3),
        formatting_score=round(formatting_score, 3),
        sections_found=sections_found,
        sections_missing=sections_missing,
        suggestions=suggestions,
        keyword_matches=keyword_matches[:10],
    )


def _analyze_sections(text_lower: str, parsed_data: Optional[dict]) -> tuple:
    """Analyze which resume sections are present."""
    sections_found = []
    sections_missing = []
    section_suggestions = []
    total_weight = sum(s["weight"] for s in CRITICAL_SECTIONS.values())
    earned_weight = 0

    for section_name, config in CRITICAL_SECTIONS.items():
        indicators = config["indicators"]
        found = any(indicator in text_lower for indicator in indicators)

        # Additional check from parsed_data
        if not found and parsed_data:
            if section_name == "contact":
                found = bool(parsed_data.get("email") or parsed_data.get("phone"))
            elif section_name == "skills":
                skills = parsed_data.get("skills", {})
                found = bool(skills.get("technical") or skills.get("soft"))
            elif section_name == "experience":
                found = bool(parsed_data.get("experience"))
            elif section_name == "education":
                found = bool(parsed_data.get("education"))

        if found:
            sections_found.append(section_name)
            earned_weight += config["weight"]
        else:
            sections_missing.append(section_name)
            section_suggestions.append(config["suggestion"])

    completeness_score = (earned_weight / total_weight) * 100
    return completeness_score, sections_found, sections_missing, section_suggestions


def _analyze_keywords(text: str) -> tuple:
    """Analyze action keyword usage."""
    text_lower = text.lower()
    words = text_lower.split()
    total_words = len(words)

    if total_words == 0:
        return 0.0, []

    matched_keywords = []
    for kw in ATS_FRIENDLY_KEYWORDS:
        if kw in text_lower:
            matched_keywords.append(kw)

    # Keyword density: ratio of action keyword occurrences to total words
    keyword_count = sum(text_lower.count(kw) for kw in matched_keywords)
    density = keyword_count / max(total_words, 1)

    # Normalize to 0-1 range (target density ~0.02-0.05)
    normalized = min(1.0, density / 0.03)

    return round(normalized, 3), matched_keywords


def _analyze_readability(text: str) -> float:
    """
    Analyze text readability.
    Checks sentence length, paragraph structure, bullet usage.
    """
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    if not lines:
        return 0.0

    scores = []

    # 1. Average line length (target: 60-120 chars for bullets, up to 200 for descriptions)
    line_lengths = [len(l) for l in lines]
    avg_length = sum(line_lengths) / len(line_lengths)
    if 30 <= avg_length <= 150:
        scores.append(1.0)
    elif avg_length < 30:
        scores.append(0.5)  # Too short - might be mostly headers
    else:
        scores.append(0.7)  # Long lines

    # 2. Bullet point usage
    bullet_lines = sum(1 for l in lines if l.startswith(('•', '-', '*', '–', '▪', '○')))
    bullet_ratio = bullet_lines / len(lines)
    if 0.2 <= bullet_ratio <= 0.6:
        scores.append(1.0)
    elif bullet_ratio > 0:
        scores.append(0.7)
    else:
        scores.append(0.5)

    # 3. Section variety (different line lengths indicate structure)
    length_variety = len(set(min(l, 10) for l in line_lengths)) / 10
    scores.append(min(1.0, length_variety))

    # 4. Total line count (good resumes have 25-100 lines of content)
    if 25 <= len(lines) <= 100:
        scores.append(1.0)
    elif len(lines) >= 15:
        scores.append(0.7)
    else:
        scores.append(0.4)

    return sum(scores) / len(scores)


def _analyze_formatting(text: str) -> tuple:
    """Detect ATS-unfriendly formatting patterns."""
    score = 1.0
    suggestions = []

    bad_pattern_count = 0
    for pattern in ATS_BAD_PATTERNS:
        matches = re.findall(pattern, text)
        bad_pattern_count += len(matches)

    if bad_pattern_count > 5:
        score -= 0.3
        suggestions.append(
            "Remove special symbols and unicode characters — they confuse ATS parsers. Use plain text bullets (-)."
        )
    elif bad_pattern_count > 0:
        score -= 0.1

    # Check for tables (many pipe chars)
    pipe_count = text.count('|')
    if pipe_count > 10:
        score -= 0.2
        suggestions.append(
            "Avoid using tables in your resume. ATS systems often cannot parse table content correctly."
        )

    # Check for excessive use of all-caps
    words = text.split()
    all_caps_words = sum(1 for w in words if len(w) > 3 and w.isupper())
    if len(words) > 0 and all_caps_words / len(words) > 0.2:
        score -= 0.1
        suggestions.append("Reduce the use of ALL CAPS text — it can confuse ATS parsers.")

    return max(0.0, score), suggestions


def _deduplicate(lst: list) -> list:
    """Remove duplicate strings from a list while preserving order."""
    seen = set()
    result = []
    for item in lst:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
