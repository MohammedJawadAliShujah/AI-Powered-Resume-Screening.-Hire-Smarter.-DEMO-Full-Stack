"""
Resume endpoints – upload, list, fetch, set-primary, delete, ATS score.
"""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.resume_dtos import (
    ATSScoreResponse,
    ResumeDetailResponse,
    ResumeResponse,
)
from app.application.services.resume_service import ResumeService
from app.core.dependencies import get_current_user, get_db
from app.infrastructure.database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/resumes", tags=["Resumes"])

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def _get_resume_service(db: AsyncSession = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


# ─────────────────────────────────────────────────────────────────────────────
# POST /
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a new resume",
)
async def upload_resume(
    file: Annotated[UploadFile, File(description="Resume file (PDF, DOCX, or TXT, max 10 MB)")],
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> ResumeDetailResponse:
    """
    Upload a resume file for the authenticated user.

    - Validates file type and size.
    - Stores the file and creates a Resume record.
    - Triggers async parsing pipeline.
    """
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type: {file.content_type}. Allowed: PDF, DOCX, TXT.",
        )

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large. Maximum allowed size is 10 MB.",
        )

    resume = await service.upload_resume(
        user_id=current_user.id,
        file_name=file.filename or "resume",
        file_type=file.content_type or "application/octet-stream",
        file_content=contents,
    )
    logger.info("Resume uploaded: %s by user %s", resume.id, current_user.id)
    return resume


# ─────────────────────────────────────────────────────────────────────────────
# GET /
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/",
    response_model=list[ResumeResponse],
    status_code=status.HTTP_200_OK,
    summary="List all resumes for the current user",
)
async def list_resumes(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> list[ResumeResponse]:
    """Return all resume records belonging to the authenticated user."""
    resumes = await service.get_user_resumes(user_id=current_user.id)
    return resumes


# ─────────────────────────────────────────────────────────────────────────────
# GET /{resume_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific resume with parsed data",
)
async def get_resume(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> ResumeDetailResponse:
    """
    Fetch a resume by ID, including parsed data if available.

    Access is restricted to the owner or an admin.
    """
    resume = await service.get_resume_detail(resume_id=resume_id, user_id=current_user.id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


# ─────────────────────────────────────────────────────────────────────────────
# DELETE /{resume_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resume",
)
async def delete_resume(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> None:
    """
    Permanently delete a resume and its associated file from storage.

    Only the owner or admin may delete a resume.
    """
    deleted = await service.delete_resume(resume_id=resume_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /{resume_id}/set-primary
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{resume_id}/set-primary",
    response_model=ResumeResponse,
    status_code=status.HTTP_200_OK,
    summary="Set a resume as the primary resume",
)
async def set_primary_resume(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> ResumeResponse:
    """
    Mark the specified resume as the user's primary (default) resume.

    All other resumes for this user will be unset.
    """
    resume = await service.set_primary(resume_id=resume_id, user_id=current_user.id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


# ─────────────────────────────────────────────────────────────────────────────
# GET /{resume_id}/ats-score
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{resume_id}/ats-score",
    response_model=ATSScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Get ATS compliance score and suggestions for a resume",
)
async def get_ats_score(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ResumeService, Depends(_get_resume_service)],
) -> ATSScoreResponse:
    """
    Analyse a resume and return an ATS compatibility score with improvement
    suggestions, completeness breakdown, keyword density, and readability metrics.
    """
    score = await service.get_ats_score(resume_id=resume_id, user_id=current_user.id)
    if not score:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found or not yet parsed.",
        )
    return score
