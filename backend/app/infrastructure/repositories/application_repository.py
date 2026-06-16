"""
Application repository – async CRUD, analytics, and domain-specific queries.
"""

import logging
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.entities.application import Application
from app.domain.entities.job import Job
from app.domain.entities.ranking import Ranking
from app.domain.entities.user import User
from app.infrastructure.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class ApplicationRepository(BaseRepository[Application]):
    """Async repository for Application entities."""

    model = Application

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ------------------------------------------------------------------ #
    # Domain-specific queries                                              #
    # ------------------------------------------------------------------ #

    async def get_by_job_id(
        self,
        job_id: UUID,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Application], int]:
        """
        Return paginated applications for a job, with candidate/resume/ranking
        eagerly loaded to avoid N+1 queries.
        """
        offset = (page - 1) * size

        base = select(Application).where(Application.job_id == job_id)
        count_base = (
            select(func.count())
            .select_from(Application)
            .where(Application.job_id == job_id)
        )

        if status:
            base = base.where(Application.status == status)
            count_base = count_base.where(Application.status == status)

        total: int = (await self.session.execute(count_base)).scalar_one()

        stmt = (
            base.options(
                selectinload(Application.candidate),  # type: ignore[attr-defined]
                selectinload(Application.resume),     # type: ignore[attr-defined]
                selectinload(Application.ranking),    # type: ignore[attr-defined]
            )
            .order_by(Application.created_at.desc())
            .offset(offset)
            .limit(size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_candidate_id(
        self,
        candidate_id: UUID,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Application], int]:
        """
        Return paginated applications submitted by a candidate, with job/resume/
        ranking eagerly loaded.
        """
        offset = (page - 1) * size

        base = select(Application).where(Application.candidate_id == candidate_id)
        count_base = (
            select(func.count())
            .select_from(Application)
            .where(Application.candidate_id == candidate_id)
        )

        if status:
            base = base.where(Application.status == status)
            count_base = count_base.where(Application.status == status)

        total: int = (await self.session.execute(count_base)).scalar_one()

        stmt = (
            base.options(
                selectinload(Application.job),     # type: ignore[attr-defined]
                selectinload(Application.resume),  # type: ignore[attr-defined]
                selectinload(Application.ranking), # type: ignore[attr-defined]
            )
            .order_by(Application.created_at.desc())
            .offset(offset)
            .limit(size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def check_existing(
        self,
        candidate_id: UUID,
        job_id: UUID,
    ) -> Optional[Application]:
        """Return the existing application for (candidate, job) or None."""
        stmt = select(Application).where(
            and_(
                Application.candidate_id == candidate_id,
                Application.job_id == job_id,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_ranking(self, application_id: UUID) -> Optional[Application]:
        """Fetch an application with its ranking eagerly loaded."""
        stmt = (
            select(Application)
            .options(
                selectinload(Application.ranking),    # type: ignore[attr-defined]
                selectinload(Application.candidate),  # type: ignore[attr-defined]
                selectinload(Application.resume),     # type: ignore[attr-defined]
                selectinload(Application.job),        # type: ignore[attr-defined]
            )
            .where(Application.id == application_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------ #
    # Analytics                                                            #
    # ------------------------------------------------------------------ #

    async def get_recruiter_analytics(self, recruiter_id: UUID) -> dict[str, Any]:
        """
        Aggregate dashboard analytics for a recruiter.

        Returns a dict with:
            total_applications, total_jobs, applications_by_status,
            applications_by_job, recent_applications, top_skills,
            score_distribution, hiring_funnel
        """
        # Total jobs by recruiter
        total_jobs_result = await self.session.execute(
            select(func.count(Job.id)).where(Job.recruiter_id == recruiter_id)
        )
        total_jobs: int = total_jobs_result.scalar_one() or 0

        # Total applications across recruiter\'s jobs
        total_apps_result = await self.session.execute(
            select(func.count(Application.id))
            .join(Job, Job.id == Application.job_id)
            .where(Job.recruiter_id == recruiter_id)
        )
        total_applications: int = total_apps_result.scalar_one() or 0

        # Applications grouped by status
        by_status_result = await self.session.execute(
            select(Application.status, func.count(Application.id).label("cnt"))
            .join(Job, Job.id == Application.job_id)
            .where(Job.recruiter_id == recruiter_id)
            .group_by(Application.status)
        )
        applications_by_status: dict[str, int] = {
            row.status: row.cnt for row in by_status_result.all()
        }

        # Applications grouped by job (top 10 by volume)
        by_job_result = await self.session.execute(
            select(
                Job.id.label("job_id"),
                Job.title.label("job_title"),
                func.count(Application.id).label("count"),
            )
            .join(Application, Application.job_id == Job.id, isouter=True)
            .where(Job.recruiter_id == recruiter_id)
            .group_by(Job.id, Job.title)
            .order_by(func.count(Application.id).desc())
            .limit(10)
        )
        applications_by_job = [
            {"job_id": str(row.job_id), "job_title": row.job_title, "count": row.count}
            for row in by_job_result.all()
        ]

        # 10 most recent applications
        recent_result = await self.session.execute(
            select(
                Application.id,
                Application.status,
                Application.created_at,
                Job.title.label("job_title"),
                User.full_name.label("candidate_name"),
            )
            .join(Job, Job.id == Application.job_id)
            .join(User, User.id == Application.candidate_id)
            .where(Job.recruiter_id == recruiter_id)
            .order_by(Application.created_at.desc())
            .limit(10)
        )
        recent_applications = [
            {
                "id": str(row.id),
                "status": row.status,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "job_title": row.job_title,
                "candidate_name": row.candidate_name,
            }
            for row in recent_result.all()
        ]

        # Score distribution buckets (0-20, 20-40, 40-60, 60-80, 80-100)
        score_dist_result = await self.session.execute(
            select(
                case(
                    (Ranking.overall_score < 20, "0-20"),
                    (Ranking.overall_score < 40, "20-40"),
                    (Ranking.overall_score < 60, "40-60"),
                    (Ranking.overall_score < 80, "60-80"),
                    else_="80-100",
                ).label("bucket"),
                func.count(Ranking.id).label("cnt"),
            )
            .join(Application, Application.id == Ranking.application_id)
            .join(Job, Job.id == Application.job_id)
            .where(Job.recruiter_id == recruiter_id)
            .group_by("bucket")
        )
        score_distribution = [
            {"bucket": row.bucket, "count": row.cnt}
            for row in score_dist_result.all()
        ]

        # Hiring funnel (ordered pipeline stages)
        funnel_stages = [
            "pending", "reviewing", "shortlisted",
            "interview_scheduled", "offered", "hired",
        ]
        hiring_funnel = {
            stage: applications_by_status.get(stage, 0) for stage in funnel_stages
        }

        # Top skills placeholder – requires JSON aggregation (DB-specific)
        # Returning empty list; populate via service layer if needed.
        top_skills: list = []

        return {
            "total_applications": total_applications,
            "total_jobs": total_jobs,
            "applications_by_status": applications_by_status,
            "applications_by_job": applications_by_job,
            "recent_applications": recent_applications,
            "top_skills": top_skills,
            "score_distribution": score_distribution,
            "hiring_funnel": hiring_funnel,
        }

    async def get_candidate_stats(self, candidate_id: UUID) -> dict[str, Any]:
        """
        Aggregate dashboard stats for a candidate.

        Returns:
            total_applications, by_status, avg_match_score, recent_applications
        """
        # Total applications
        total_result = await self.session.execute(
            select(func.count(Application.id)).where(
                Application.candidate_id == candidate_id
            )
        )
        total_applications: int = total_result.scalar_one() or 0

        # By status breakdown
        by_status_result = await self.session.execute(
            select(Application.status, func.count(Application.id).label("cnt"))
            .where(Application.candidate_id == candidate_id)
            .group_by(Application.status)
        )
        by_status: dict[str, int] = {row.status: row.cnt for row in by_status_result.all()}

        # Average match score
        avg_score_result = await self.session.execute(
            select(func.avg(Ranking.overall_score))
            .join(Application, Application.id == Ranking.application_id)
            .where(Application.candidate_id == candidate_id)
        )
        avg_match_score: Optional[float] = avg_score_result.scalar_one()

        # Recent 5 applications with job title
        recent_result = await self.session.execute(
            select(
                Application.id,
                Application.status,
                Application.created_at,
                Job.title.label("job_title"),
                Job.company.label("company"),
            )
            .join(Job, Job.id == Application.job_id)
            .where(Application.candidate_id == candidate_id)
            .order_by(Application.created_at.desc())
            .limit(5)
        )
        recent_applications = [
            {
                "id": str(row.id),
                "status": row.status,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "job_title": row.job_title,
                "company": row.company,
            }
            for row in recent_result.all()
        ]

        return {
            "total_applications": total_applications,
            "by_status": by_status,
            "avg_match_score": round(avg_match_score, 2) if avg_match_score else None,
            "recent_applications": recent_applications,
        }
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 10 – app/infrastructure/repositories/ranking_repository.py