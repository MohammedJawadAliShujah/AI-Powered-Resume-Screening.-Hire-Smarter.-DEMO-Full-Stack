"""
Analytics endpoints – recruiter dashboard, candidate dashboard, rankings, job stats.
"""

import logging
from typing import Annotated, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.application_dtos import RankingResponse
from app.core.dependencies import get_current_user, get_current_recruiter, get_db
from app.infrastructure.database.models import User, Application, Ranking
from app.infrastructure.repositories.application_repository import ApplicationRepository
from app.infrastructure.repositories.ranking_repository import RankingRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ─────────────────────────────────────────────────────────────────────────────
# GET /recruiter/dashboard
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/recruiter/dashboard",
    status_code=status.HTTP_200_OK,
    summary="Recruiter dashboard analytics",
)
async def recruiter_dashboard(
    current_user: Annotated[User, Depends(get_current_recruiter)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """
    Return comprehensive analytics for the authenticated recruiter:
    - Total applications & jobs
    - Applications by status & per-job breakdown
    - Recent applications
    - AI score distribution
    - Hiring funnel metrics
    """
    repo = ApplicationRepository(db)
    analytics = await repo.get_recruiter_analytics(recruiter_id=current_user.id)
    return analytics


# ─────────────────────────────────────────────────────────────────────────────
# GET /candidate/dashboard
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/candidate/dashboard",
    status_code=status.HTTP_200_OK,
    summary="Candidate dashboard statistics",
)
async def candidate_dashboard(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    target_candidate_id: Optional[UUID] = Query(
        None,
        description="Admin/recruiter can pass a candidate_id to view their stats",
    ),
) -> dict[str, Any]:
    """
    Return statistics for a candidate:
    - Total applications & status breakdown
    - Average AI match score
    - Recent application activity
    """
    # Determine which candidate to query
    if target_candidate_id and current_user.role in {"admin", "recruiter"}:
        candidate_id = target_candidate_id
    else:
        candidate_id = current_user.id

    repo = ApplicationRepository(db)
    stats = await repo.get_candidate_stats(candidate_id=candidate_id)
    return stats


# ─────────────────────────────────────────────────────────────────────────────
# GET /jobs/{job_id}/rankings
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/jobs/{job_id}/rankings",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Paginated AI rankings for a job (recruiter only)",
)
async def job_rankings(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    min_score: Optional[float] = Query(None, ge=0.0, le=100.0),
) -> dict[str, Any]:
    """
    Return a paginated list of ranked candidates for a specific job.

    Results are ordered by overall_score descending and support an optional
    minimum score filter.
    """
    repo = RankingRepository(db)
    rankings = await repo.get_job_rankings(
        job_id=job_id,
        page=page,
        size=size,
        min_score=min_score,
    )
    total = await repo.count_job_rankings(job_id=job_id)
    pages = (total + size - 1) // size

    serialized = [RankingResponse.model_validate(r) for r in rankings]
    return {
        "items": [r.model_dump() for r in serialized],
        "total": total,
        "page": page,
        "size": size,
        "pages": pages,
    }


# ─────────────────────────────────────────────────────────────────────────────
# GET /jobs/{job_id}/stats
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/jobs/{job_id}/stats",
    status_code=status.HTTP_200_OK,
    summary="Aggregate statistics for a specific job",
)
async def job_stats(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """
    Return aggregate statistics for a job posting:
    - total applicants
    - number shortlisted
    - average AI match score
    - applications by status
    - top-10 ranked candidates
    """
    from sqlalchemy import func, select

    # Total applicants
    total_result = await db.execute(
        select(func.count(Application.id)).where(Application.job_id == job_id)
    )
    total: int = total_result.scalar_one() or 0

    # Shortlisted count
    shortlisted_result = await db.execute(
        select(func.count(Application.id)).where(
            Application.job_id == job_id,
            Application.status == "shortlisted",
        )
    )
    shortlisted: int = shortlisted_result.scalar_one() or 0

    # Average match score
    avg_result = await db.execute(
        select(func.avg(Ranking.overall_score))
        .join(Application, Application.id == Ranking.application_id)
        .where(Application.job_id == job_id)
    )
    avg_score: Optional[float] = avg_result.scalar_one()

    # By status
    by_status_result = await db.execute(
        select(Application.status, func.count(Application.id).label("cnt"))
        .where(Application.job_id == job_id)
        .group_by(Application.status)
    )
    by_status: dict[str, int] = {row.status: row.cnt for row in by_status_result.all()}

    # Top 10 candidates
    ranking_repo = RankingRepository(db)
    top_rankings = await ranking_repo.get_top_candidates(job_id=job_id, limit=10)
    top_candidates = [RankingResponse.model_validate(r).model_dump() for r in top_rankings]

    return {
        "total": total,
        "shortlisted": shortlisted,
        "avg_score": round(avg_score, 2) if avg_score is not None else None,
        "by_status": by_status,
        "top_candidates": top_candidates,
    }
