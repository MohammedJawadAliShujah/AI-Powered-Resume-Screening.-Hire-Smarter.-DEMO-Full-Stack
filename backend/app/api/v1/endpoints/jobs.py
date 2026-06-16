"""
Job posting endpoints – CRUD, publish/close, and match recomputation.
"""

import logging
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.job_dtos import (
    JobCreate,
    JobListResponse,
    JobResponse,
    JobUpdate,
)
from app.application.services.job_service import JobService
from app.core.dependencies import get_current_recruiter, get_db
from app.infrastructure.database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _get_job_service(db: AsyncSession = Depends(get_db)) -> JobService:
    return JobService(db)


# ─────────────────────────────────────────────────────────────────────────────
# POST /
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new job posting (recruiter only)",
)
async def create_job(
    payload: JobCreate,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> JobResponse:
    """Create a new job posting. Only accessible by recruiters and admins."""
    job = await service.create_job(recruiter_id=current_user.id, data=payload)
    logger.info("Job created: %s by recruiter %s", job.id, current_user.id)
    return job


# ─────────────────────────────────────────────────────────────────────────────
# GET /
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/",
    response_model=JobListResponse,
    status_code=status.HTTP_200_OK,
    summary="List job postings (public)",
)
async def list_jobs(
    service: Annotated[JobService, Depends(_get_job_service)],
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by job status"),
    search: Optional[str] = Query(None, description="Search in title, description, company"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> JobListResponse:
    """
    Browse paginated job postings. No authentication required.

    Supports optional filtering by status and full-text search.
    """
    return await service.list_jobs(
        status=status_filter,
        search_query=search,
        page=page,
        size=size,
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /{job_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{job_id}",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single job posting by ID (public)",
)
async def get_job(
    job_id: UUID,
    service: Annotated[JobService, Depends(_get_job_service)],
) -> JobResponse:
    """Retrieve a job posting by its ID. No authentication required."""
    job = await service.get_job(job_id=job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /{job_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{job_id}",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a job posting (recruiter, owner only)",
)
async def update_job(
    job_id: UUID,
    payload: JobUpdate,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> JobResponse:
    """
    Partially update a job posting.

    The authenticated recruiter must own the job (or be an admin).
    """
    job = await service.update_job(
        job_id=job_id,
        recruiter_id=current_user.id,
        data=payload,
        is_admin=current_user.role == "admin",
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or you do not have permission to edit it.",
        )
    return job


# ─────────────────────────────────────────────────────────────────────────────
# DELETE /{job_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a job posting (recruiter, owner only)",
)
async def delete_job(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> None:
    """Delete a job posting. Only the owning recruiter or an admin may delete."""
    deleted = await service.delete_job(
        job_id=job_id,
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or you do not have permission to delete it.",
        )


# ─────────────────────────────────────────────────────────────────────────────
# POST /{job_id}/publish
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{job_id}/publish",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
    summary="Publish a draft job posting (recruiter only)",
)
async def publish_job(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> JobResponse:
    """Transition a job from draft to active (published) status."""
    job = await service.change_status(
        job_id=job_id,
        new_status="active",
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or not in a publishable state.",
        )
    return job


# ─────────────────────────────────────────────────────────────────────────────
# POST /{job_id}/close
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{job_id}/close",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
    summary="Close a job posting (recruiter only)",
)
async def close_job(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> JobResponse:
    """Close a job posting, preventing new applications."""
    job = await service.change_status(
        job_id=job_id,
        new_status="closed",
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or not in a closeable state.",
        )
    return job


# ─────────────────────────────────────────────────────────────────────────────
# POST /{job_id}/recompute-matches
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{job_id}/recompute-matches",
    status_code=status.HTTP_200_OK,
    summary="Recompute AI match scores for all applications (recruiter only)",
)
async def recompute_matches(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[JobService, Depends(_get_job_service)],
) -> dict:
    """
    Trigger a recomputation of AI match/ranking scores for every application
    on this job. Useful after updating job description or required skills.

    Returns the number of applications reprocessed.
    """
    count = await service.recompute_matches(
        job_id=job_id,
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    if count is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found or permission denied.",
        )
    return {"message": "Match scores recomputed successfully.", "count": count}
