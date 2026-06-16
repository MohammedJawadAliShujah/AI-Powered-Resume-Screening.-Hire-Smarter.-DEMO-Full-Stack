"""
Ranking repository – async CRUD + ranking-specific domain queries.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.entities.application import Application
from app.domain.entities.ranking import Ranking
from app.infrastructure.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class RankingRepository(BaseRepository[Ranking]):
    """Async repository for Ranking entities."""

    model = Ranking

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ------------------------------------------------------------------ #
    # Domain-specific queries                                              #
    # ------------------------------------------------------------------ #

    async def get_by_application_id(self, application_id: UUID) -> Optional[Ranking]:
        """Return the ranking for a specific application, or None."""
        stmt = select(Ranking).where(Ranking.application_id == application_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_job_rankings(
        self,
        job_id: UUID,
        page: int = 1,
        size: int = 20,
        min_score: Optional[float] = None,
    ) -> list[Ranking]:
        """
        Return paginated rankings for all applications on a job, ordered by
        overall_score descending. Eagerly loads application.candidate and
        application.resume to prevent N+1 queries.
        """
        offset = (page - 1) * size

        stmt = (
            select(Ranking)
            .join(Application, Application.id == Ranking.application_id)
            .options(
                selectinload(Ranking.application).selectinload(Application.candidate),  # type: ignore[attr-defined]
                selectinload(Ranking.application).selectinload(Application.resume),     # type: ignore[attr-defined]
            )
            .where(Application.job_id == job_id)
            .order_by(Ranking.overall_score.desc())
            .offset(offset)
            .limit(size)
        )

        if min_score is not None:
            stmt = stmt.where(Ranking.overall_score >= min_score)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_job_rankings(self, job_id: UUID) -> int:
        """Return the total count of ranking records for a specific job."""
        stmt = (
            select(func.count(Ranking.id))
            .join(Application, Application.id == Ranking.application_id)
            .where(Application.job_id == job_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one() or 0

    async def update_rank_positions(self, job_id: UUID) -> None:
        """
        Recompute and persist rank_position for all applications on *job_id*
        based on descending overall_score.

        Rank 1 = highest score.
        """
        # Fetch all ranking IDs ordered by score (descending)
        stmt = (
            select(Ranking.id)
            .join(Application, Application.id == Ranking.application_id)
            .where(Application.job_id == job_id)
            .order_by(Ranking.overall_score.desc())
        )
        result = await self.session.execute(stmt)
        ranking_ids = [row for row in result.scalars().all()]

        # Update rank_position for each ranking record
        for position, ranking_id in enumerate(ranking_ids, start=1):
            stmt_update = (
                update(Ranking)
                .where(Ranking.id == ranking_id)
                .values(rank_position=position)
            )
            await self.session.execute(stmt_update)

        await self.session.commit()
        logger.info(
            "Updated rank positions for %d applications on job %s",
            len(ranking_ids),
            job_id,
        )

    async def get_top_candidates(
        self,
        job_id: UUID,
        limit: int = 10,
    ) -> list[Ranking]:
        """
        Return the top-N ranked candidates for a job, with eager loading of
        application.candidate and application.resume.
        """
        stmt = (
            select(Ranking)
            .join(Application, Application.id == Ranking.application_id)
            .options(
                selectinload(Ranking.application).selectinload(Application.candidate),  # type: ignore[attr-defined]
                selectinload(Ranking.application).selectinload(Application.resume),     # type: ignore[attr-defined]
            )
            .where(Application.job_id == job_id)
            .order_by(Ranking.overall_score.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_for_application(
        self,
        application_id: UUID,
        data: dict,
    ) -> Ranking:
        """
        Create or update a Ranking record for the given application.

        Checks for an existing record first and updates it in-place; otherwise
        creates a new one.
        """
        existing = await self.get_by_application_id(application_id)
        if existing:
            for key, value in data.items():
                setattr(existing, key, value)
            await self.session.commit()
            await self.session.refresh(existing)
            return existing

        new_ranking = Ranking(application_id=application_id, **data)  # type: ignore[call-arg]
        self.session.add(new_ranking)
        await self.session.commit()
        await self.session.refresh(new_ranking)
        return new_ranking
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 11 – app/api/v1/endpoints/auth.py