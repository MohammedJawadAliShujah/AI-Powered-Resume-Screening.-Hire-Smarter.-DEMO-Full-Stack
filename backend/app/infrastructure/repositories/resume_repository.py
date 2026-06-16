"""
Resume repository – async CRUD + domain-specific queries.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.entities.resume import Resume
from app.infrastructure.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class ResumeRepository(BaseRepository[Resume]):
    """Async repository for Resume entities."""

    model = Resume

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ------------------------------------------------------------------ #
    # Domain-specific queries                                              #
    # ------------------------------------------------------------------ #

    async def get_by_user_id(self, user_id: UUID) -> list[Resume]:
        """Return all resumes belonging to a specific user, newest first."""
        stmt = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_primary_resume(self, user_id: UUID) -> Optional[Resume]:
        """Return the user\'s currently active primary resume, or None."""
        stmt = select(Resume).where(
            Resume.user_id == user_id,
            Resume.is_primary == True,  # noqa: E712
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def unset_primary_for_user(self, user_id: UUID) -> None:
        """Clear the is_primary flag on all resumes owned by *user_id*."""
        stmt = (
            update(Resume)
            .where(Resume.user_id == user_id)
            .values(is_primary=False)
        )
        await self.session.execute(stmt)
        await self.session.commit()
        logger.debug("Unset primary resume for user %s", user_id)

    async def get_with_parsed_data(self, resume_id: UUID) -> Optional[Resume]:
        """
        Fetch a resume and eagerly load its *parsed_data* relationship.

        Uses selectinload to avoid N+1 queries.
        """
        stmt = (
            select(Resume)
            .options(selectinload(Resume.parsed_data))  # type: ignore[attr-defined]
            .where(Resume.id == resume_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_embedding(self, resume_id: UUID) -> Optional[Resume]:
        """
        Fetch a resume and eagerly load its *embedding* relationship.

        Uses selectinload to avoid N+1 queries.
        """
        stmt = (
            select(Resume)
            .options(selectinload(Resume.embedding))  # type: ignore[attr-defined]
            .where(Resume.id == resume_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_unparsed(self, limit: int = 50) -> list[Resume]:
        """Return resumes that have not yet been parsed (background processing)."""
        stmt = (
            select(Resume)
            .where(Resume.is_parsed == False)  # noqa: E712
            .order_by(Resume.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def mark_as_parsed(self, resume_id: UUID, ats_score: Optional[float] = None) -> None:
        """Mark a resume as successfully parsed, optionally recording its ATS score."""
        values: dict = {"is_parsed": True}
        if ats_score is not None:
            values["ats_score"] = ats_score
        stmt = update(Resume).where(Resume.id == resume_id).values(**values)
        await self.session.execute(stmt)
        await self.session.commit()
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 8 – app/infrastructure/repositories/job_repository.py