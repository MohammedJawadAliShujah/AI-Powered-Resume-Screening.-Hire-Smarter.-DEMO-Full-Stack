"""
Users API endpoints — /api/v1/users/*

Admin and self-service endpoints for user management:
listing all users (admin), fetching any user by ID, partial profile
updates (admin or self), and deactivation (admin only).
"""

from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.user_dtos import (
    UserListResponse,
    UserResponse,
    UserUpdate,
)
from app.application.services.user_service import UserService
from app.core.dependencies import get_current_admin, get_current_user
from app.infrastructure.database.models import User, UserRole
from app.infrastructure.database.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


# ─────────────────────────────────────────────────────────────
# Dependency factory
# ─────────────────────────────────────────────────────────────


def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    """Inject UserService with a scoped database session."""
    return UserService(db)


# ─────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────


@router.get(
    "/",
    response_model=UserListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all users (admin only)",
    responses={
        200: {"description": "Paginated user list."},
        401: {"description": "Not authenticated."},
        403: {"description": "Admin access required."},
    },
)
async def list_users(
    role: Optional[UserRole] = Query(
        default=None,
        description="Filter users by role.",
    ),
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)."),
    size: int = Query(default=20, ge=1, le=100, description="Items per page."),
    search: Optional[str] = Query(
        default=None,
        min_length=1,
        description="Optional search term to match name or email.",
    ),
    _admin: User = Depends(get_current_admin),
    user_service: UserService = Depends(get_user_service),
) -> UserListResponse:
    """
    Retrieve a paginated list of all users.

    **Admin only.** Supports optional filtering by ``role`` and full-text
    search against name and email via ``search``.
    """
    logger.info(
        "GET /users/ — admin=%s role=%s page=%d search=%s",
        _admin.id, role, page, search,
    )
    if search:
        return await user_service.search_users(search, role=role, page=page, size=size)
    return await user_service.get_users(role=role, page=page, size=size)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a user by ID (admin or self)",
    responses={
        200: {"description": "User profile."},
        401: {"description": "Not authenticated."},
        403: {"description": "Insufficient permissions."},
        404: {"description": "User not found."},
    },
)
async def get_user(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Retrieve a user profile by their UUID.

    - **Admins** may look up any user.
    - **Non-admins** may only retrieve their own profile.
    """
    is_admin = str(current_user.role) == UserRole.ADMIN
    is_self = current_user.id == user_id

    if not (is_admin or is_self):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this profile.",
        )

    logger.info("GET /users/%s — requester=%s", user_id, current_user.id)
    return await user_service.get_user_by_id(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a user profile (admin or self)",
    responses={
        200: {"description": "Updated user profile."},
        401: {"description": "Not authenticated."},
        403: {"description": "Insufficient permissions."},
        404: {"description": "User not found."},
        422: {"description": "Validation error."},
    },
)
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Partially update a user's profile.

    - **Admins** may update any user.
    - **Non-admins** may only update their own profile.

    Only fields present in the request body are modified.
    """
    is_admin = str(current_user.role) == UserRole.ADMIN
    is_self = current_user.id == user_id

    if not (is_admin or is_self):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this profile.",
        )

    logger.info("PATCH /users/%s — requester=%s", user_id, current_user.id)
    return await user_service.update_profile(user_id, payload)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a user account (admin only)",
    responses={
        204: {"description": "User deactivated successfully."},
        401: {"description": "Not authenticated."},
        403: {"description": "Admin access required."},
        404: {"description": "User not found."},
    },
)
async def deactivate_user(
    user_id: UUID,
    _admin: User = Depends(get_current_admin),
    user_service: UserService = Depends(get_user_service),
) -> None:
    """
    Soft-deactivate a user account (sets ``is_active = False``).

    **Admin only.** The user record and all associated data are preserved
    for audit purposes; only the ability to authenticate is revoked.
    Attempting to delete your own admin account is not prevented at this
    layer — add a guard in the service if required.
    """
    logger.info("DELETE /users/%s — admin=%s", user_id, _admin.id)
    await user_service.deactivate_user(user_id)
