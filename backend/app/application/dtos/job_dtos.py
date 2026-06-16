"""
Job Data Transfer Objects (DTOs) using Pydantic v2.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JobCreate(BaseModel):
    """Schema for creating a new job posting."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=10)
    company: str = Field(..., min_length=1, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    employment_type: Optional[str] = Field(None, max_length=100)
    experience_level: Optional[str] = Field(None, max_length=100)
    min_experience_years: Optional[float] = Field(None, ge=0)
    max_experience_years: Optional[float] = Field(None, ge=0)
    salary_min: Optional[int] = Field(None, ge=0)
    salary_max: Optional[int] = Field(None, ge=0)
    salary_currency: str = Field(default="USD", max_length=10)
    is_remote: bool = False
    deadline: Optional[datetime] = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)

    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            allowed = {"full_time", "part_time", "contract", "internship", "freelance"}
            if v not in allowed:
                raise ValueError(f"employment_type must be one of: {', '.join(sorted(allowed))}")
        return v

    @field_validator("experience_level")
    @classmethod
    def validate_experience_level(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            allowed = {"entry", "mid", "senior", "lead", "executive"}
            if v not in allowed:
                raise ValueError(f"experience_level must be one of: {', '.join(sorted(allowed))}")
        return v

    @field_validator("max_experience_years")
    @classmethod
    def validate_max_experience(cls, v: Optional[float], info: Any) -> Optional[float]:
        return v

    model_config = ConfigDict(arbitrary_types_allowed=True)


class JobUpdate(BaseModel):
    """Schema for partially updating a job posting."""

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    company: Optional[str] = Field(None, min_length=1, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    employment_type: Optional[str] = Field(None, max_length=100)
    experience_level: Optional[str] = Field(None, max_length=100)
    min_experience_years: Optional[float] = Field(None, ge=0)
    max_experience_years: Optional[float] = Field(None, ge=0)
    salary_min: Optional[int] = Field(None, ge=0)
    salary_max: Optional[int] = Field(None, ge=0)
    salary_currency: Optional[str] = Field(None, max_length=10)
    is_remote: Optional[bool] = None
    deadline: Optional[datetime] = None
    required_skills: Optional[list[str]] = None
    preferred_skills: Optional[list[str]] = None


class JobResponse(BaseModel):
    """Schema for returning a job posting in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recruiter_id: UUID
    title: str
    description: str
    company: str
    location: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "USD"
    is_remote: bool = False
    status: str
    deadline: Optional[datetime] = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    application_count: int = 0


class JobListResponse(BaseModel):
    """Paginated list of job postings."""

    items: list[JobResponse]
    total: int
    page: int
    size: int
    pages: int


class JobStatusUpdate(BaseModel):
    """Schema for updating job status."""

    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"draft", "active", "paused", "closed"}
        if v not in allowed:
            raise ValueError(f"status must be one of: {', '.join(sorted(allowed))}")
        return v
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 4 – app/application/dtos/application_dtos.py