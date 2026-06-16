"""
Job Service — manages job posting lifecycle including NLP parsing and embedding generation.
"""
import logging
import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.ai.embedding_engine import (
    generate_embedding,
    prepare_job_embedding_text,
)
from app.infrastructure.database.models import Job, JobEmbedding, JobStatus
from app.infrastructure.repositories.job_repository import JobRepository

logger = logging.getLogger(__name__)

# Common tech skill keywords for JD parsing
JD_SKILL_PATTERN_LIST = [
    "python", "javascript", "typescript", "java", "c++", "go", "rust",
    "react", "vue", "angular", "node.js", "fastapi", "django", "flask",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform",
    "tensorflow", "pytorch", "scikit-learn", "spark", "kafka",
    "git", "ci/cd", "agile", "scrum", "rest", "graphql", "grpc",
    "microservices", "linux", "bash", "sql", "html", "css",
]

EDUCATION_LEVEL_KEYWORDS = {
    "phd": "PhD",
    "doctorate": "PhD",
    "master": "Master's",
    "mba": "MBA",
    "bachelor": "Bachelor's",
    "degree": "Bachelor's",
    "diploma": "Diploma",
]


class JobService:
    """Service for job posting management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = JobRepository(db)

    async def create_job(
        self,
        recruiter_id: uuid.UUID,
        job_data: dict,
    ) -> Job:
        """Create a new job posting and generate its embedding."""
        # Parse JD to extract structured requirements if not provided
        if not job_data.get("required_skills") and job_data.get("description"):
            job_data["required_skills"] = self._extract_skills_from_jd(job_data["description"])

        if not job_data.get("required_education") and job_data.get("description"):
            job_data["required_education"] = self._extract_education_from_jd(job_data["description"])

        if not job_data.get("keywords"):
            job_data["keywords"] = job_data.get("required_skills", [])[:20]

        # Create job
        job = Job(
            recruiter_id=recruiter_id,
            **{k: v for k, v in job_data.items() if hasattr(Job, k)},
        )
        job = await self.repo.create(job)

        # Generate and store embedding
        await self._generate_job_embedding(job)

        logger.info(f"Job created: {job.id} '{job.title}' by recruiter {recruiter_id}")
        return job

    async def update_job(
        self,
        job_id: uuid.UUID,
        recruiter_id: uuid.UUID,
        update_data: dict,
    ) -> Job:
        """Update a job posting and regenerate its embedding."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Not your job posting")

        # If description changed, re-parse skills
        if "description" in update_data and not update_data.get("required_skills"):
            update_data["required_skills"] = self._extract_skills_from_jd(update_data["description"])

        job = await self.repo.update(job_id, update_data)

        # Regenerate embedding
        await self._generate_job_embedding(job, regenerate=True)

        return job

    async def delete_job(
        self, job_id: uuid.UUID, recruiter_id: uuid.UUID
    ) -> None:
        """Delete a job posting."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Not your job posting")

        await self.repo.delete(job_id)
        logger.info(f"Job {job_id} deleted by recruiter {recruiter_id}")

    async def get_job(self, job_id: uuid.UUID) -> Job:
        """Get a single job posting."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    async def list_jobs(
        self,
        status: Optional[str] = None,
        recruiter_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> dict:
        """List jobs with filtering and pagination."""
        jobs, total = await self.repo.search_jobs(
            status=status,
            recruiter_id=recruiter_id,
            search_query=search,
            page=page,
            size=size,
        )
        return {
            "items": jobs,
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }

    async def publish_job(
        self, job_id: uuid.UUID, recruiter_id: uuid.UUID
    ) -> Job:
        """Publish a draft job."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Not your job posting")

        return await self.repo.update(job_id, {"status": JobStatus.ACTIVE.value})

    async def close_job(
        self, job_id: uuid.UUID, recruiter_id: uuid.UUID
    ) -> Job:
        """Close a job posting."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Not your job posting")

        return await self.repo.update(job_id, {"status": JobStatus.CLOSED.value})

    async def _generate_job_embedding(
        self, job: Job, regenerate: bool = False
    ) -> None:
        """Generate and store embedding for a job."""
        try:
            from app.infrastructure.repositories.job_repository import JobEmbeddingRepository
            emb_repo = JobEmbeddingRepository(self.db)

            job_dict = {
                "title": job.title,
                "description": job.description,
                "required_skills": job.required_skills or [],
                "preferred_skills": job.preferred_skills or [],
                "experience_level": job.experience_level,
                "required_education": job.required_education,
            }

            embedding_text = prepare_job_embedding_text(job_dict)
            embedding_vector = generate_embedding(embedding_text)

            if regenerate:
                existing = await emb_repo.get_by_job_id(job.id)
                if existing:
                    await emb_repo.update(existing.id, {
                        "embedding": embedding_vector,
                        "embedding_dim": len(embedding_vector),
                    })
                    return

            embedding_record = JobEmbedding(
                job_id=job.id,
                model_name=settings.EMBEDDING_MODEL,
                embedding=embedding_vector,
                embedding_dim=len(embedding_vector),
            )
            self.db.add(embedding_record)
            await self.db.commit()

        except Exception as e:
            logger.error(f"Failed to generate job embedding for {job.id}: {e}")

    @staticmethod
    def _extract_skills_from_jd(description: str) -> list[str]:
        """Extract required skills from job description text."""
        import re
        desc_lower = description.lower()
        found = []
        for skill in JD_SKILL_PATTERN_LIST:
            if re.search(r'\b' + re.escape(skill) + r'\b', desc_lower):
                found.append(skill.title() if len(skill) > 3 else skill.upper())
        return found[:20]

    @staticmethod
    def _extract_education_from_jd(description: str) -> Optional[str]:
        """Extract required education level from job description."""
        desc_lower = description.lower()
        for kw, level in EDUCATION_LEVEL_KEYWORDS.items():
            if kw in desc_lower:
                return level
        return None


from typing import Optional
from app.core.config import settings
