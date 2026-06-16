"""
Job and JobEmbedding repositories – async CRUD + domain-specific queries.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.entities.job import Job, JobEmbedding
from app.infrastructure.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class JobRepository(BaseRepository[Job]):
    """Async repository for Job entities."""

    model = Job

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ------------------------------------------------------------------ #
    # Domain-specific queries                                              #
    # ------------------------------------------------------------------ #

    async def get_by_recruiter_id(
        self,
        recruiter_id: UUID,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Job], int]:
        """Return paginated jobs owned by a recruiter, optionally filtered by status."""
        offset = (page - 1) * size

        base = select(Job).where(Job.recruiter_id == recruiter_id)
        count_base = select(func.count()).select_from(Job).where(Job.recruiter_id == recruiter_id)

        if status:
            base = base.where(Job.status == status)
            count_base = count_base.where(Job.status == status)

        total: int = (await self.session.execute(count_base)).scalar_one()

        stmt = base.order_by(Job.created_at.desc()).offset(offset).limit(size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def search_jobs(
        self,
        status: Optional[str] = None,
        recruiter_id: Optional[UUID] = None,
        search_query: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Job], int]:
        """
        General-purpose job search with optional filters.

        Supports full-text search across title, description, and company.
        """
        offset = (page - 1) * size

        stmt = select(Job)
        count_stmt = select(func.count()).select_from(Job)

        conditions = []
        if status:
            conditions.append(Job.status == status)
        if recruiter_id:
            conditions.append(Job.recruiter_id == recruiter_id)
        if search_query:
            pattern = f"%{search_query.strip()}%"
            conditions.append(
                or_(
                    Job.title.ilike(pattern),
                    Job.description.ilike(pattern),
                    Job.company.ilike(pattern),
                )
            )

        if conditions:
            from sqlalchemy import and_
            stmt = stmt.where(and_(*conditions))
            count_stmt = count_stmt.where(and_(*conditions))

        total: int = (await self.session.execute(count_stmt)).scalar_one()

        stmt = stmt.order_by(Job.created_at.desc()).offset(offset).limit(size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_with_embedding(self, job_id: UUID) -> Optional[Job]:
        """Fetch a job and eagerly load its embedding relationship."""
        stmt = (
            select(Job)
            .options(selectinload(Job.embedding))  # type: ignore[attr-defined]
            .where(Job.id == job_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_jobs(
        self,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Job], int]:
        """Return all jobs with status=\'active\', newest first."""
        offset = (page - 1) * size

        count_stmt = select(func.count()).select_from(Job).where(Job.status == "active")
        total: int = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(Job)
            .where(Job.status == "active")
            .order_by(Job.created_at.desc())
            .offset(offset)
            .limit(size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total


class JobEmbeddingRepository(BaseRepository[JobEmbedding]):
    """Async repository for JobEmbedding entities."""

    model = JobEmbedding

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_job_id(self, job_id: UUID) -> Optional[JobEmbedding]:
        """Return the embedding record for a specific job, or None."""
        stmt = select(JobEmbedding).where(JobEmbedding.job_id == job_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 9 – app/infrastructure/repositories/application_repository.py