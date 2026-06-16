"""
Application Data Transfer Objects (DTOs) using Pydantic v2.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApplicationCreate(BaseModel):
    """Schema for submitting a new job application."""

    job_id: UUID
    resume_id: Optional[UUID] = None
    cover_letter: Optional[str] = Field(None, max_length=5000)


class ApplicationStatusUpdate(BaseModel):
    """Schema for updating the status of an application (recruiter action)."""

    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {
            "pending",
            "reviewing",
            "shortlisted",
            "interview_scheduled",
            "rejected",
            "offered",
            "hired",
            "withdrawn",
        }
        if v not in allowed:
            raise ValueError(f"status must be one of: {', '.join(sorted(allowed))}")
        return v


class RankingResponse(BaseModel):
    """Schema for returning AI ranking/match results for an application."""

    model_config = ConfigDict(from_attributes=True)

    overall_score: float
    semantic_score: float
    skill_score: float
    experience_score: float
    education_score: float
    skill_matches: list[Any] = Field(default_factory=list)
    missing_skills: list[Any] = Field(default_factory=list)
    ai_summary: Optional[str] = None
    rank_position: Optional[int] = None
    is_shortlisted: bool = False


class ApplicationResponse(BaseModel):
    """Full application response including job info, candidate info, and ranking."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    candidate_id: UUID
    resume_id: Optional[UUID] = None
    status: str
    cover_letter: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Flattened job info
    job_title: Optional[str] = Field(None, description="From related job")
    job_company: Optional[str] = Field(None, description="From related job")

    # Flattened candidate info
    candidate_full_name: Optional[str] = Field(None, description="From related user")
    candidate_email: Optional[str] = Field(None, description="From related user")

    # AI ranking result
    ranking: Optional[RankingResponse] = None


class RecruiterNoteCreate(BaseModel):
    """Schema for a recruiter adding a note to an application."""

    content: str = Field(..., min_length=1, max_length=5000)
    is_private: bool = True


class RecruiterNoteResponse(BaseModel):
    """Schema for returning a recruiter note."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    recruiter_id: UUID
    content: str
    is_private: bool
    created_at: datetime


class PaginatedApplications(BaseModel):
    """Paginated list of applications."""

    items: list[ApplicationResponse]
    total: int
    page: int
    size: int
    pages: int
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 5 – app/infrastructure/repositories/base_repository.py