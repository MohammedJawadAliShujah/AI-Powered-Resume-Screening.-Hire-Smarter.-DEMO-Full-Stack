"""
NLP Resume Parser using spaCy.
Extracts structured information from raw resume text:
- Personal info (name, email, phone, location, LinkedIn, GitHub)
- Skills (technical, soft, tools)
- Work experience (company, title, years, duration)
- Education (degree, institution, year, GPA)
- Certifications
- Projects
- Total experience calculation
"""
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Optional
from functools import lru_cache

logger = logging.getLogger(__name__)

# ─── Common skill taxonomy ─────────────────────────────────────────────────
TECH_SKILLS = {
    # Languages
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "perl",
    "bash", "shell", "powershell", "sql", "html", "css", "dart",
    # Frameworks / Libraries
    "react", "vue", "angular", "next.js", "nuxt", "svelte", "fastapi",
    "django", "flask", "express", "spring", "laravel", "rails", "fastify",
    "nestjs", "graphql", "rest", "grpc", "celery", "sqlalchemy",
    # Data / AI / ML
    "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy",
    "scipy", "matplotlib", "seaborn", "plotly", "spark", "hadoop",
    "kafka", "airflow", "mlflow", "dbt", "langchain", "openai",
    "hugging face", "transformers", "spacy", "nltk",
    # Databases
    "postgresql", "mysql", "sqlite", "mongodb", "redis", "elasticsearch",
    "cassandra", "dynamodb", "neo4j", "influxdb", "clickhouse",
    # Cloud & DevOps
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "ansible",
    "jenkins", "github actions", "gitlab ci", "circleci", "prometheus",
    "grafana", "nginx", "apache", "linux", "git",
    # Other tech
    "microservices", "event-driven", "serverless", "websockets", "oauth",
    "jwt", "api", "ci/cd", "agile", "scrum", "devops", "devsecops",
}

SOFT_SKILLS = {
    "leadership", "communication", "teamwork", "problem solving",
    "critical thinking", "time management", "creativity", "adaptability",
    "collaboration", "project management", "mentoring", "negotiation",
    "presentation", "analytical", "detail-oriented", "self-motivated",
}

EDUCATION_DEGREES = {
    "bachelor", "b.sc", "b.s", "b.e", "b.tech", "be", "btech",
    "master", "m.sc", "m.s", "m.tech", "mtech", "mba", "m.e",
    "phd", "ph.d", "doctorate", "associate", "diploma", "certificate",
    "b.com", "bcom", "b.a", "ba", "llb", "mbbs", "md",
}

EDUCATION_KEYWORDS = {
    "university", "college", "institute", "school", "academy",
    "polytechnic", "faculty", "department",
}

CERTIFICATION_KEYWORDS = {
    "certified", "certification", "certificate", "aws certified",
    "google certified", "pmp", "cissp", "ceh", "comptia", "cka",
    "ckad", "rhce", "mcse", "ccna", "ccnp", "azure certified",
}

SECTION_HEADERS = {
    "experience": ["experience", "work experience", "professional experience",
                   "employment history", "work history", "career"],
    "education": ["education", "academic background", "qualifications",
                  "academic qualifications", "educational background"],
    "skills": ["skills", "technical skills", "core skills", "key skills",
               "competencies", "expertise", "technologies"],
    "projects": ["projects", "personal projects", "academic projects",
                 "notable projects", "key projects"],
    "certifications": ["certifications", "certificates", "licenses",
                       "accreditations", "professional development"],
    "summary": ["summary", "objective", "profile", "about", "overview",
                "professional summary", "career objective"],
    "awards": ["awards", "honors", "achievements", "recognition"],
    "languages": ["languages", "language proficiency"],
}


@dataclass
class ParsedResume:
    """Structured representation of a parsed resume."""
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    summary: Optional[str] = None
    skills: dict = field(default_factory=lambda: {"technical": [], "soft": [], "tools": []})
    experience: list = field(default_factory=list)
    education: list = field(default_factory=list)
    certifications: list = field(default_factory=list)
    projects: list = field(default_factory=list)
    languages: list = field(default_factory=list)
    awards: list = field(default_factory=list)
    total_experience_years: float = 0.0
    highest_education_level: Optional[str] = None


@lru_cache(maxsize=1)
def _load_spacy_model():
    """Load spaCy model once and cache it."""
    import spacy
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        logger.warning("spaCy model 'en_core_web_sm' not found. Running: python -m spacy download en_core_web_sm")
        import subprocess
        subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
        return spacy.load("en_core_web_sm")


def parse_resume(raw_text: str) -> ParsedResume:
    """
    Main entry point: parse raw resume text into a structured ParsedResume object.
    
    Args:
        raw_text: Raw text extracted from a resume file
    
    Returns:
        ParsedResume with all extracted fields populated
    """
    if not raw_text or not raw_text.strip():
        return ParsedResume()

    result = ParsedResume()

    # Extract each field
    result.email = _extract_email(raw_text)
    result.phone = _extract_phone(raw_text)
    result.linkedin_url = _extract_linkedin(raw_text)
    result.github_url = _extract_github(raw_text)
    result.candidate_name = _extract_name(raw_text)
    result.location = _extract_location(raw_text)

    # Section-based extraction
    sections = _split_into_sections(raw_text)
    result.summary = _extract_summary(sections, raw_text)
    result.skills = _extract_skills(raw_text, sections)
    result.experience = _extract_experience(sections, raw_text)
    result.education = _extract_education(sections, raw_text)
    result.certifications = _extract_certifications(sections, raw_text)
    result.projects = _extract_projects(sections)
    result.languages = _extract_languages(sections)
    result.awards = _extract_awards(sections)

    # Computed fields
    result.total_experience_years = _calculate_total_experience(result.experience)
    result.highest_education_level = _get_highest_education(result.education)

    return result


def _extract_email(text: str) -> Optional[str]:
    """Extract first email address from text."""
    pattern = r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
    match = re.search(pattern, text)
    return match.group(0).lower() if match else None


def _extract_phone(text: str) -> Optional[str]:
    """Extract first phone number from text."""
    patterns = [
        r'\+?1?\s*[\(\-]?\s*\d{3}\s*[\)\-\.]?\s*\d{3}[\s\-\.]\d{4}',
        r'\+\d{1,3}[\s\-]?\d{5,}',
        r'\b\d{10}\b',
        r'\b\d{3}[\-\.]\d{3}[\-\.]\d{4}\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return re.sub(r'\s+', ' ', match.group(0).strip())
    return None


def _extract_linkedin(text: str) -> Optional[str]:
    """Extract LinkedIn profile URL."""
    pattern = r'(?:linkedin\.com/in/|linkedin\.com/pub/)([A-Za-z0-9\-\_]+)'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return f"https://linkedin.com/in/{match.group(1)}"
    return None


def _extract_github(text: str) -> Optional[str]:
    """Extract GitHub profile URL."""
    pattern = r'(?:github\.com/)([A-Za-z0-9\-\_]+)'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return f"https://github.com/{match.group(1)}"
    return None


def _extract_name(text: str) -> Optional[str]:
    """
    Extract candidate name using spaCy NER.
    Falls back to heuristics (first non-contact line).
    """
    try:
        nlp = _load_spacy_model()
        # Only process first 500 chars to get the header info
        doc = nlp(text[:500])
        for ent in doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                return ent.text.strip()
    except Exception as e:
        logger.warning(f"spaCy name extraction failed: {e}")

    # Fallback heuristic: first capitalized multi-word line
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for line in lines[:5]:
        # Skip lines that look like contacts
        if any(x in line.lower() for x in ['@', 'http', 'phone', 'email', '+', 'linkedin', 'github']):
            continue
        # Name-like: 2-4 words, all capitalized
        words = line.split()
        if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
            return line
    return None


def _extract_location(text: str) -> Optional[str]:
    """Extract location using spaCy GPE entities."""
    try:
        nlp = _load_spacy_model()
        doc = nlp(text[:1000])
        locations = [ent.text.strip() for ent in doc.ents if ent.label_ in ("GPE", "LOC")]
        if locations:
            return locations[0]
    except Exception as e:
        logger.warning(f"spaCy location extraction failed: {e}")
    return None


def _split_into_sections(text: str) -> dict[str, str]:
    """
    Split resume text into named sections based on common section headers.
    Returns dict mapping section_name -> section_content.
    """
    lines = text.split('\n')
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for line in lines:
        line_lower = line.strip().lower()
        matched_section = None

        for section_name, keywords in SECTION_HEADERS.items():
            if any(line_lower == kw or line_lower.startswith(kw) for kw in keywords):
                # Check it looks like a header (short line, possibly all caps)
                if len(line.strip()) < 60:
                    matched_section = section_name
                    break

        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return {k: '\n'.join(v) for k, v in sections.items()}


def _extract_summary(sections: dict, raw_text: str) -> Optional[str]:
    """Extract professional summary section."""
    summary_text = sections.get("summary", "").strip()
    if summary_text and len(summary_text) > 30:
        return summary_text[:1000]
    return None


def _extract_skills(raw_text: str, sections: dict) -> dict:
    """
    Extract skills by matching against skill taxonomy.
    Checks skill section primarily, then full text.
    """
    skill_text = (sections.get("skills", "") + "\n" + raw_text).lower()

    technical_found = []
    soft_found = []

    for skill in TECH_SKILLS:
        # Use word boundary matching
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, skill_text, re.IGNORECASE):
            technical_found.append(skill.title() if len(skill) > 3 else skill.upper())

    for skill in SOFT_SKILLS:
        if skill in skill_text:
            soft_found.append(skill.title())

    # Deduplicate
    technical_found = list(dict.fromkeys(technical_found))
    soft_found = list(dict.fromkeys(soft_found))

    return {
        "technical": technical_found[:40],
        "soft": soft_found[:15],
        "tools": [],  # Can be extended with tools taxonomy
    }


def _extract_experience(sections: dict, raw_text: str) -> list:
    """
    Extract work experience entries.
    Identifies company/title/duration patterns.
    """
    exp_text = sections.get("experience", raw_text)
    if not exp_text:
        return []

    experiences = []
    # Common date range pattern: Jan 2020 – Present | 2019-2022 | etc.
    date_pattern = (
        r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+\d{4}|'
        r'\d{4})'
        r'\s*[-–—to]+\s*'
        r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+\d{4}|'
        r'\d{4}|[Pp]resent|[Cc]urrent|[Nn]ow)'
    )

    lines = exp_text.split('\n')
    current_entry: dict[str, Any] = {}

    for line in lines:
        line = line.strip()
        if not line:
            continue

        date_match = re.search(date_pattern, line, re.IGNORECASE)
        if date_match:
            if current_entry:
                experiences.append(current_entry)
            date_str = date_match.group(0)
            years = _parse_duration_years(date_str)
            current_entry = {
                "duration": date_str,
                "years": round(years, 1),
                "title": "",
                "company": "",
                "description": "",
            }
        elif current_entry:
            # Try to fill title/company from subsequent lines
            if not current_entry.get("title"):
                current_entry["title"] = line[:200]
            elif not current_entry.get("company"):
                current_entry["company"] = line[:200]
            else:
                current_entry["description"] = (
                    current_entry.get("description", "") + " " + line
                )[:500]

    if current_entry:
        experiences.append(current_entry)

    return experiences[:10]  # Cap at 10 experience entries


def _parse_duration_years(date_str: str) -> float:
    """Calculate number of years from a date range string."""
    import datetime

    month_map = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }

    current_year = datetime.datetime.now().year
    current_month = datetime.datetime.now().month

    # Find all year mentions
    years = re.findall(r'\d{4}', date_str)
    if not years:
        return 0.0

    start_year = int(years[0])
    is_current = bool(re.search(r'present|current|now', date_str, re.IGNORECASE))

    if is_current or len(years) < 2:
        end_year = current_year
        end_month = current_month
    else:
        end_year = int(years[-1])
        end_month = 12  # assume December if not specified

    # Try to get start month
    start_month_match = re.search(r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)', 
                                   date_str.lower())
    start_month = month_map.get(start_month_match.group(1)[:3], 1) if start_month_match else 1

    months_diff = (end_year - start_year) * 12 + (end_month - start_month)
    return max(0.0, months_diff / 12)


def _extract_education(sections: dict, raw_text: str) -> list:
    """Extract education entries."""
    edu_text = sections.get("education", raw_text[:3000])
    if not edu_text:
        return []

    education = []
    lines = [l.strip() for l in edu_text.split('\n') if l.strip()]

    i = 0
    while i < len(lines):
        line = lines[i]
        line_lower = line.lower()

        # Check if line contains degree keyword
        has_degree = any(deg in line_lower for deg in EDUCATION_DEGREES)
        has_edu_kw = any(kw in line_lower for kw in EDUCATION_KEYWORDS)

        if has_degree or has_edu_kw:
            entry: dict[str, Any] = {
                "degree": "",
                "institution": "",
                "year": None,
                "gpa": None,
                "field_of_study": "",
            }

            # Extract degree
            for deg in sorted(EDUCATION_DEGREES, key=len, reverse=True):
                if deg in line_lower:
                    entry["degree"] = deg.upper()
                    break

            # Extract year
            year_match = re.search(r'\b(19|20)\d{2}\b', line)
            if year_match:
                entry["year"] = int(year_match.group(0))

            # Extract GPA
            gpa_match = re.search(r'(?:gpa|cgpa)[:\s]*(\d+\.\d+)', line_lower)
            if gpa_match:
                entry["gpa"] = float(gpa_match.group(1))

            entry["institution"] = line[:200]

            # Look at next line for more info
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if not any(deg in next_line.lower() for deg in EDUCATION_DEGREES):
                    if not entry.get("year"):
                        year_match2 = re.search(r'\b(19|20)\d{2}\b', next_line)
                        if year_match2:
                            entry["year"] = int(year_match2.group(0))

            education.append(entry)

        i += 1

    return education[:5]


def _extract_certifications(sections: dict, raw_text: str) -> list:
    """Extract certifications."""
    cert_text = sections.get("certifications", "")
    if not cert_text:
        # Search full text for certification keywords
        lines = raw_text.split('\n')
        cert_lines = [
            l.strip() for l in lines
            if any(kw in l.lower() for kw in CERTIFICATION_KEYWORDS) and len(l.strip()) > 10
        ]
        cert_text = '\n'.join(cert_lines[:10])

    certs = []
    for line in cert_text.split('\n'):
        line = line.strip()
        if len(line) > 10:
            year_match = re.search(r'\b(19|20)\d{2}\b', line)
            certs.append({
                "name": line[:200],
                "issuer": "",
                "year": int(year_match.group(0)) if year_match else None,
            })

    return certs[:10]


def _extract_projects(sections: dict) -> list:
    """Extract project entries."""
    proj_text = sections.get("projects", "")
    if not proj_text:
        return []

    projects = []
    lines = [l.strip() for l in proj_text.split('\n') if l.strip()]

    current_project: dict[str, str] = {}
    for line in lines:
        if len(line) < 80 and (line.istitle() or line.isupper() or line.startswith('•')):
            if current_project:
                projects.append(current_project)
            current_project = {"name": line.lstrip('•').strip(), "description": "", "tech_stack": []}
        elif current_project:
            current_project["description"] += " " + line

    if current_project:
        projects.append(current_project)

    # Extract tech stack from project descriptions
    for proj in projects:
        desc_lower = proj.get("description", "").lower()
        tech = [s.title() for s in TECH_SKILLS if re.search(r'\b' + re.escape(s) + r'\b', desc_lower)]
        proj["tech_stack"] = tech[:10]

    return projects[:10]


def _extract_languages(sections: dict) -> list:
    """Extract spoken languages."""
    lang_text = sections.get("languages", "")
    if not lang_text:
        return []

    proficiency_levels = ["native", "fluent", "professional", "conversational", "basic", "beginner"]
    languages = []

    for line in lang_text.split('\n'):
        line = line.strip().lstrip('•').strip()
        if not line:
            continue
        prof = ""
        for level in proficiency_levels:
            if level in line.lower():
                prof = level.title()
                break
        if line:
            languages.append({"language": line[:50], "proficiency": prof})

    return languages[:10]


def _extract_awards(sections: dict) -> list:
    """Extract awards and honors."""
    awards_text = sections.get("awards", "")
    if not awards_text:
        return []

    awards = []
    for line in awards_text.split('\n'):
        line = line.strip().lstrip('•').strip()
        if len(line) > 5:
            year_match = re.search(r'\b(19|20)\d{2}\b', line)
            awards.append({
                "name": line[:200],
                "year": int(year_match.group(0)) if year_match else None,
            })

    return awards[:10]


def _calculate_total_experience(experience: list) -> float:
    """Calculate total years of experience from experience entries."""
    return sum(entry.get("years", 0) for entry in experience)


def _get_highest_education(education: list) -> Optional[str]:
    """Determine the highest education level achieved."""
    hierarchy = {
        "phd": 6, "ph.d": 6, "doctorate": 6,
        "master": 5, "m.sc": 5, "m.s": 5, "mba": 5, "m.tech": 5, "mtech": 5,
        "bachelor": 4, "b.sc": 4, "b.s": 4, "b.tech": 4, "btech": 4, "be": 4,
        "associate": 3,
        "diploma": 2,
        "certificate": 1,
    }

    highest = None
    highest_level = 0

    for edu in education:
        degree = edu.get("degree", "").lower()
        for deg, level in hierarchy.items():
            if deg in degree and level > highest_level:
                highest_level = level
                highest = edu.get("degree")

    return highest
