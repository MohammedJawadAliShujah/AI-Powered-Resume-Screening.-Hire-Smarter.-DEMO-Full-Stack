"""
Resume Data Transfer Objects (DTOs) using Pydantic v2.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResumeResponse(BaseModel):
    """Schema for returning resume metadata in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    file_name: str
    file_size: int
    file_type: str
    is_primary: bool
    is_parsed: bool
    ats_score: Optional[float] = None
    created_at: datetime
    raw_text: Optional[str] = None


class ParsedResumeResponse(BaseModel):
    """Schema for returning parsed resume data."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[UUID] = None
    resume_id: Optional[UUID] = None

    # Contact & personal
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None

    # Skills
    skills: Optional[list[str]] = None
    technical_skills: Optional[list[str]] = None
    soft_skills: Optional[list[str]] = None

    # Experience
    total_experience_years: Optional[float] = None
    experience: Optional[list[dict[str, Any]]] = None

    # Education
    education: Optional[list[dict[str, Any]]] = None
    highest_degree: Optional[str] = None

    # Certifications & other
    certifications: Optional[list[str]] = None
    languages: Optional[list[str]] = None
    projects: Optional[list[dict[str, Any]]] = None
    awards: Optional[list[str]] = None

    # Metadata
    parsed_at: Optional[datetime] = None
    parser_version: Optional[str] = None


class ResumeDetailResponse(BaseModel):
    """Full resume response including optional parsed data."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    file_name: str
    file_size: int
    file_type: str
    is_primary: bool
    is_parsed: bool
    ats_score: Optional[float] = None
    created_at: datetime
    raw_text: Optional[str] = None
    parsed_data: Optional[ParsedResumeResponse] = None


class ATSScoreResponse(BaseModel):
    """ATS compliance score breakdown for a resume."""

    ats_score: float = Field(..., ge=0.0, le=100.0, description="Overall ATS score 0-100")
    suggestions: list[str] = Field(default_factory=list)
    completeness_score: float = Field(..., ge=0.0, le=100.0)
    keyword_density: float = Field(..., ge=0.0, le=100.0)
    readability_score: float = Field(..., ge=0.0, le=100.0)
    sections_found: list[str] = Field(default_factory=list)
    sections_missing: list[str] = Field(default_factory=list)
    keyword_matches: list[str] = Field(default_factory=list)
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 3 – app/application/dtos/job_dtos.py