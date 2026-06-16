import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


class TimestampMixin:
    """Mixin that adds created_at and updated_at timestamp columns."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UserRole(str, enum.Enum):
    CANDIDATE = "candidate"
    RECRUITER = "recruiter"
    ADMIN = "admin"


class ApplicationStatus(str, enum.Enum):
    APPLIED = "applied"
    REVIEWING = "reviewing"
    SHORTLISTED = "shortlisted"
    INTERVIEW = "interview"
    OFFERED = "offered"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class JobStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


# ─────────────────────────────────────────────────────────────
# Users Table
# ─────────────────────────────────────────────────────────────
class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum(UserRole, name="userrole"), nullable=False, default=UserRole.CANDIDATE
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    resumes: Mapped[list["Resume"]] = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="recruiter", cascade="all, delete-orphan")
    applications: Mapped[list["Application"]] = relationship("Application", back_populates="candidate", cascade="all, delete-orphan")
    notes: Mapped[list["RecruiterNote"]] = relationship("RecruiterNote", back_populates="recruiter", cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_users_email_role", "email", "role"),
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"


# ─────────────────────────────────────────────────────────────
# Resumes Table
# ─────────────────────────────────────────────────────────────
class Resume(TimestampMixin, Base):
    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)  # pdf | docx
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_parsed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    parse_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ats_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="resumes")
    parsed_data: Mapped[Optional["ParsedResumeData"]] = relationship(
        "ParsedResumeData", back_populates="resume", uselist=False, cascade="all, delete-orphan"
    )
    embedding: Mapped[Optional["ResumeEmbedding"]] = relationship(
        "ResumeEmbedding", back_populates="resume", uselist=False, cascade="all, delete-orphan"
    )
    applications: Mapped[list["Application"]] = relationship("Application", back_populates="resume")

    def __repr__(self) -> str:
        return f"<Resume id={self.id} user_id={self.user_id} file={self.file_name}>"


# ─────────────────────────────────────────────────────────────
# Parsed Resume Data Table
# ─────────────────────────────────────────────────────────────
class ParsedResumeData(TimestampMixin, Base):
    __tablename__ = "parsed_resume_data"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    # Extracted entities
    candidate_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    github_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Structured arrays stored as JSON
    skills: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)           # {technical: [], soft: [], tools: []}
    experience: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)       # [{company, title, duration, years}]
    education: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)        # [{degree, institution, year, gpa}]
    certifications: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)   # [{name, issuer, year}]
    projects: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)         # [{name, description, tech_stack}]
    languages: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)        # [{language, proficiency}]
    awards: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Computed metrics
    total_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    highest_education_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # ATS analysis
    ats_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ats_suggestions: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    completeness_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    keyword_density: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    readability_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # AI summary
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    resume: Mapped["Resume"] = relationship("Resume", back_populates="parsed_data")

    def __repr__(self) -> str:
        return f"<ParsedResumeData id={self.id} resume_id={self.resume_id}>"


# ─────────────────────────────────────────────────────────────
# Resume Embeddings Table
# ─────────────────────────────────────────────────────────────
class ResumeEmbedding(TimestampMixin, Base):
    __tablename__ = "resume_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    embedding: Mapped[dict] = mapped_column(JSON, nullable=False)  # stored as list of floats
    embedding_dim: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    resume: Mapped["Resume"] = relationship("Resume", back_populates="embedding")

    def __repr__(self) -> str:
        return f"<ResumeEmbedding id={self.id} resume_id={self.resume_id} dim={self.embedding_dim}>"


# ─────────────────────────────────────────────────────────────
# Jobs Table
# ─────────────────────────────────────────────────────────────
class Job(TimestampMixin, Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    employment_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # full-time | part-time | contract
    experience_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # entry | mid | senior | lead
    min_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salary_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(JobStatus, name="jobstatus"), default=JobStatus.DRAFT, nullable=False
    )
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Parsed requirements
    required_skills: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)   # [skill strings]
    preferred_skills: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    required_education: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    keywords: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    recruiter: Mapped["User"] = relationship("User", back_populates="jobs")
    embedding: Mapped[Optional["JobEmbedding"]] = relationship(
        "JobEmbedding", back_populates="job", uselist=False, cascade="all, delete-orphan"
    )
    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_jobs_status_created", "status", "created_at"),
        Index("ix_jobs_recruiter_status", "recruiter_id", "status"),
    )

    def __repr__(self) -> str:
        return f"<Job id={self.id} title={self.title} status={self.status}>"


# ─────────────────────────────────────────────────────────────
# Job Embeddings Table
# ─────────────────────────────────────────────────────────────
class JobEmbedding(TimestampMixin, Base):
    __tablename__ = "job_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    embedding: Mapped[dict] = mapped_column(JSON, nullable=False)
    embedding_dim: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="embedding")

    def __repr__(self) -> str:
        return f"<JobEmbedding id={self.id} job_id={self.job_id}>"


# ─────────────────────────────────────────────────────────────
# Applications Table
# ─────────────────────────────────────────────────────────────
class Application(TimestampMixin, Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        Enum(ApplicationStatus, name="applicationstatus"),
        default=ApplicationStatus.APPLIED,
        nullable=False,
    )
    cover_letter: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    candidate_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="applications")
    candidate: Mapped["User"] = relationship("User", back_populates="applications")
    resume: Mapped[Optional["Resume"]] = relationship("Resume", back_populates="applications")
    ranking: Mapped[Optional["Ranking"]] = relationship(
        "Ranking", back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    recruiter_notes: Mapped[list["RecruiterNote"]] = relationship(
        "RecruiterNote", back_populates="application", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("job_id", "candidate_id", name="uq_application_job_candidate"),
        Index("ix_applications_job_status", "job_id", "status"),
        Index("ix_applications_candidate", "candidate_id"),
    )

    def __repr__(self) -> str:
        return f"<Application id={self.id} job_id={self.job_id} candidate_id={self.candidate_id}>"


# ─────────────────────────────────────────────────────────────
# Rankings Table
# ─────────────────────────────────────────────────────────────
class Ranking(TimestampMixin, Base):
    __tablename__ = "rankings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_matches: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # matched skills list
    missing_skills: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # missing required skills
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rank_position: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # rank within job applicants
    is_shortlisted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    application: Mapped["Application"] = relationship("Application", back_populates="ranking")

    __table_args__ = (
        Index("ix_rankings_overall_score", "overall_score"),
    )

    def __repr__(self) -> str:
        return f"<Ranking id={self.id} overall={self.overall_score:.1f}>"


# ─────────────────────────────────────────────────────────────
# Recruiter Notes Table
# ─────────────────────────────────────────────────────────────
class RecruiterNote(TimestampMixin, Base):
    __tablename__ = "recruiter_notes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    application: Mapped["Application"] = relationship("Application", back_populates="recruiter_notes")
    recruiter: Mapped["User"] = relationship("User", back_populates="notes")

    def __repr__(self) -> str:
        return f"<RecruiterNote id={self.id} application_id={self.application_id}>"


# ─────────────────────────────────────────────────────────────
# Notifications Table
# ─────────────────────────────────────────────────────────────
class Notification(TimestampMixin, Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(String(50), nullable=False)  # application_update | new_match | system
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # extra context data
    action_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")

    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "is_read"),
    )

    def __repr__(self) -> str:
        return f"<Notification id={self.id} user_id={self.user_id} type={self.notification_type}>"
