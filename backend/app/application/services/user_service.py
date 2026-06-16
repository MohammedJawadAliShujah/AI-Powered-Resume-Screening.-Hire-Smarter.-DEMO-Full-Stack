"""
UserService — application-layer orchestrator for user management.

Provides profile retrieval, profile update, and paginated user listing
for both self-service (candidate/recruiter) and admin workflows.
"""

from __future__ import annotations

import logging
import math
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.user_dtos import (
    UserListResponse,
    UserResponse,
    UserUpdate,
)
from app.core.config import settings
from app.infrastructure.database.models import UserRole
from app.infrastructure.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class UserService:
    """
    Orchestrates user profile and user-management business logic.

    Parameters
    ----------
    db : AsyncSession
        The scoped async database session for the current request.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._user_repo = UserRepository(db)

    # ──────────────────────────────────────────────────────────
    # Profile operations (self-service)
    # ──────────────────────────────────────────────────────────

    async def get_profile(self, user_id: UUID) -> UserResponse:
        """
        Retrieve a user's own profile by their primary key.

        Parameters
        ----------
        user_id : UUID
            The requesting user's primary key.

        Returns
        -------
        UserResponse
            The user's public profile.

        Raises
        ------
        HTTPException 404
            If no user exists with the given ID.
        """
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )
        return UserResponse.model_validate(user)

    async def update_profile(
        self,
        user_id: UUID,
        update_dto: UserUpdate,
    ) -> UserResponse:
        """
        Apply a partial profile update for a user.

        Only fields explicitly set in ``update_dto`` (i.e., not ``None``)
        are written to the database. The caller is responsible for
        ensuring they are authorised to update this user_id.

        Parameters
        ----------
        user_id : UUID
            The user to update.
        update_dto : UserUpdate
            Validated update payload.

        Returns
        -------
        UserResponse
            The updated user profile.

        Raises
        ------
        HTTPException 404
            If no user exists with the given ID.
        HTTPException 500
            If the database update fails unexpectedly.
        """
        # Validate user exists
        existing = await self._user_repo.get_by_id(user_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )

        # Build change-set — exclude unset/None values
        update_data = update_dto.model_dump(exclude_none=True)
        if not update_data:
            # Nothing to update — return current profile unchanged
            return UserResponse.model_validate(existing)

        try:
            updated = await self._user_repo.update(user_id, update_data)
            if updated is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"User {user_id} not found during update.",
                )
            logger.info("Profile updated for user id=%s fields=%s", user_id, list(update_data.keys()))
            return UserResponse.model_validate(updated)
        except HTTPException:
            raise
        except Exception as exc:
            logger.error("Profile update failed for user id=%s: %s", user_id, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Profile update failed. Please try again.",
            ) from exc

    # ──────────────────────────────────────────────────────────
    # Admin / listing operations
    # ──────────────────────────────────────────────────────────

    async def get_users(
        self,
        role: Optional[UserRole] = None,
        page: int = 1,
        size: int = 20,
    ) -> UserListResponse:
        """
        Retrieve a paginated list of users, optionally filtered by role.

        Intended for admin dashboards. The ``page`` parameter is 1-indexed.

        Parameters
        ----------
        role : Optional[UserRole]
            When provided, restrict results to users with this role.
        page : int
            Page number (1-indexed). Defaults to 1.
        size : int
            Items per page. Clamped to [1, MAX_PAGE_SIZE]. Defaults to 20.

        Returns
        -------
        UserListResponse
            Paginated user list with metadata.

        Raises
        ------
        HTTPException 422
            If page or size are out of acceptable range.
        """
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page number must be ≥ 1.",
            )
        size = min(max(1, size), settings.MAX_PAGE_SIZE)
        skip = (page - 1) * size

        try:
            if role is not None:
                users = await self._user_repo.get_by_role(
                    role, skip=skip, limit=size, active_only=False
                )
                total = await self._user_repo.count_by_role(role)
            else:
                users = await self._user_repo.get_all(skip=skip, limit=size)
                total = await self._user_repo.count()

            items = [UserResponse.model_validate(u) for u in users]
            pages = math.ceil(total / size) if size > 0 else 0

            return UserListResponse(
                items=items,
                total=total,
                page=page,
                size=size,
                pages=pages,
            )
        except Exception as exc:
            logger.error("get_users failed role=%s page=%d: %s", role, page, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve users.",
            ) from exc

    async def get_user_by_id(self, user_id: UUID) -> UserResponse:
        """
        Retrieve any user by their UUID (admin use).

        Parameters
        ----------
        user_id : UUID
            The target user's primary key.

        Returns
        -------
        UserResponse
            The user's public profile.

        Raises
        ------
        HTTPException 404
            If no user is found.
        """
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )
        return UserResponse.model_validate(user)

    async def deactivate_user(self, user_id: UUID) -> None:
        """
        Soft-deactivate a user account (admin action).

        Sets ``is_active = False`` rather than deleting the record so that
        audit trail and related data are preserved.

        Parameters
        ----------
        user_id : UUID
            The user to deactivate.

        Raises
        ------
        HTTPException 404
            If no user is found.
        HTTPException 500
            If the database update fails.
        """
        existing = await self._user_repo.get_by_id(user_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )

        try:
            await self._user_repo.update(user_id, {"is_active": False})
            logger.info("User deactivated id=%s", user_id)
        except Exception as exc:
            logger.error("Deactivation failed for user id=%s: %s", user_id, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to deactivate user.",
            ) from exc

    async def search_users(
        self,
        query: str,
        role: Optional[UserRole] = None,
        page: int = 1,
        size: int = 20,
    ) -> UserListResponse:
        """
        Full-text search for users by name or email.

        Parameters
        ----------
        query : str
            Search term matched against full_name and email.
        role : Optional[UserRole]
            Optional role filter.
        page : int
            Page number (1-indexed). Defaults to 1.
        size : int
            Items per page. Defaults to 20.

        Returns
        -------
        UserListResponse
            Paginated search results.
        """
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page must be ≥ 1.",
            )
        size = min(max(1, size), settings.MAX_PAGE_SIZE)
        skip = (page - 1) * size

        try:
            users = await self._user_repo.search_users(
                query, role=role, skip=skip, limit=size
            )
            # For search we do a second count query for pagination
            all_matches = await self._user_repo.search_users(
                query, role=role, skip=0, limit=10_000
            )
            total = len(all_matches)
            pages = math.ceil(total / size) if size > 0 else 0
            items = [UserResponse.model_validate(u) for u in users]

            return UserListResponse(
                items=items, total=total, page=page, size=size, pages=pages
            )
        except Exception as exc:
            logger.error("search_users failed query=%s: %s", query, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="User search failed.",
            ) from exc
