"""
Application endpoints – apply, list, status updates, notes, and AI match scoring.
"""

import logging
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.application_dtos import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStatusUpdate,
    PaginatedApplications,
    RankingResponse,
    RecruiterNoteCreate,
    RecruiterNoteResponse,
)
from app.application.services.application_service import ApplicationService
from app.application.services.matching_service import MatchingService
from app.core.dependencies import get_current_user, get_current_recruiter, get_db
from app.infrastructure.database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/applications", tags=["Applications"])


def _get_application_service(db: AsyncSession = Depends(get_db)) -> ApplicationService:
    return ApplicationService(db)


def _get_matching_service(db: AsyncSession = Depends(get_db)) -> MatchingService:
    return MatchingService(db)


# ─────────────────────────────────────────────────────────────────────────────
# POST /  – Submit application
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a job application (candidate only)",
)
async def apply_to_job(
    payload: ApplicationCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> ApplicationResponse:
    """
    Submit an application for a job posting.

    - Validates the job is active and accepting applications.
    - Checks for duplicate applications.
    - Uses the candidate's primary resume if resume_id is omitted.
    """
    if current_user.role != "candidate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate access required",
        )

    result = await service.submit_application(
        candidate_id=current_user.id,
        payload=payload,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied for this job.",
        )
    logger.info("Application submitted: job=%s by candidate=%s", payload.job_id, current_user.id)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# GET /my  – Candidate's own applications
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/my",
    response_model=PaginatedApplications,
    status_code=status.HTTP_200_OK,
    summary="List the current candidate's applications",
)
async def my_applications(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> PaginatedApplications:
    """Return a paginated list of the authenticated candidate's applications."""
    if current_user.role != "candidate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate access required",
        )

    return await service.get_candidate_applications(
        candidate_id=current_user.id,
        status=status_filter,
        page=page,
        size=size,
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /job/{job_id}  – All applications for a job (recruiter)
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/job/{job_id}",
    response_model=PaginatedApplications,
    status_code=status.HTTP_200_OK,
    summary="List ranked applications for a job (recruiter only)",
)
async def get_job_applications(
    job_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> PaginatedApplications:
    """
    Return paginated applications for a specific job, ordered by ranking score
    (highest first). Only accessible by the owning recruiter or admin.
    """
    return await service.get_job_applications(
        job_id=job_id,
        recruiter_id=current_user.id,
        status=status_filter,
        page=page,
        size=size,
        is_admin=current_user.role == "admin",
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /{application_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{application_id}",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single application by ID",
)
async def get_application(
    application_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> ApplicationResponse:
    """
    Fetch a specific application.

    - Candidates may only view their own applications.
    - Recruiters may view applications for their own jobs.
    - Admins may view any application.
    """
    application = await service.get_application(
        application_id=application_id,
        user_id=current_user.id,
        user_role=current_user.role,
    )
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found or access denied.",
        )
    return application


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /{application_id}/status
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{application_id}/status",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Update application status (recruiter only)",
)
async def update_application_status(
    application_id: UUID,
    payload: ApplicationStatusUpdate,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> ApplicationResponse:
    """
    Update the hiring pipeline status of an application.

    Valid transitions: pending → reviewing → shortlisted → interview_scheduled
    → offered → hired / rejected.
    """
    application = await service.update_status(
        application_id=application_id,
        new_status=payload.status,
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found or permission denied.",
        )
    return application


# ─────────────────────────────────────────────────────────────────────────────
# POST /{application_id}/withdraw
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{application_id}/withdraw",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Withdraw an application (candidate only)",
)
async def withdraw_application(
    application_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> ApplicationResponse:
    """
    Withdraw a submitted application.

    Only the applicant candidate may withdraw. Already-processed applications
    (hired/rejected) cannot be withdrawn.
    """
    if current_user.role != "candidate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate access required",
        )

    application = await service.withdraw(
        application_id=application_id,
        candidate_id=current_user.id,
    )
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found, already processed, or not yours.",
        )
    return application


# ─────────────────────────────────────────────────────────────────────────────
# POST /{application_id}/notes
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{application_id}/notes",
    response_model=RecruiterNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a recruiter note to an application",
)
async def add_note(
    application_id: UUID,
    payload: RecruiterNoteCreate,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> RecruiterNoteResponse:
    """Create a new recruiter note attached to the specified application."""
    note = await service.add_note(
        application_id=application_id,
        recruiter_id=current_user.id,
        payload=payload,
    )
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )
    return note


# ─────────────────────────────────────────────────────────────────────────────
# GET /{application_id}/notes
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{application_id}/notes",
    response_model=list[RecruiterNoteResponse],
    status_code=status.HTTP_200_OK,
    summary="List recruiter notes for an application",
)
async def get_notes(
    application_id: UUID,
    current_user: Annotated[User, Depends(get_current_recruiter)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
) -> list[RecruiterNoteResponse]:
    """Return all notes attached to the specified application (recruiter-visible)."""
    return await service.get_notes(
        application_id=application_id,
        recruiter_id=current_user.id,
        is_admin=current_user.role == "admin",
    )


# ─────────────────────────────────────────────────────────────────────────────
# POST /{application_id}/compute-match
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/{application_id}/compute-match",
    response_model=RankingResponse,
    status_code=status.HTTP_200_OK,
    summary="Trigger AI match scoring for an application",
)
async def compute_match(
    application_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ApplicationService, Depends(_get_application_service)],
    matching_service: Annotated[MatchingService, Depends(_get_matching_service)],
) -> RankingResponse:
    """
    Run the AI matching pipeline for a specific application and return the
    scoring breakdown (semantic, skill, experience, education scores).
    """
    ranking = await matching_service.compute_match(
        application_id=application_id,
        requested_by_id=current_user.id,
        user_role=current_user.role,
    )
    if not ranking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found or matching data unavailable.",
        )
    return ranking
