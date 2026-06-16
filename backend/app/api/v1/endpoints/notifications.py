"""
Notification endpoints – list, mark read, mark all read, unread count.
"""

import logging
from datetime import datetime
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.infrastructure.database.models import User, Notification

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ─────────────────────────────────────────────────────────────────────────────
# Response DTO (defined here for self-containment)
# ─────────────────────────────────────────────────────────────────────────────

class NotificationResponse(BaseModel):
    """Schema for a single notification."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime
    action_url: Optional[str] = None


class PaginatedNotifications(BaseModel):
    """Paginated list of notifications."""

    items: list[NotificationResponse]
    total: int
    page: int
    size: int
    pages: int


# ─────────────────────────────────────────────────────────────────────────────
# GET /
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/",
    response_model=PaginatedNotifications,
    status_code=status.HTTP_200_OK,
    summary="List notifications for the current user",
)
async def list_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False, description="Return only unread notifications"),
) -> PaginatedNotifications:
    """
    Return a paginated list of the authenticated user's notifications,
    ordered by creation time (newest first).
    """
    offset = (page - 1) * size

    base_filter = Notification.user_id == current_user.id
    if unread_only:
        base_filter = base_filter & (Notification.is_read == False)  # noqa: E712

    count_result = await db.execute(
        select(func.count(Notification.id)).where(base_filter)
    )
    total: int = count_result.scalar_one() or 0

    result = await db.execute(
        select(Notification)
        .where(base_filter)
        .order_by(Notification.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    notifications = list(result.scalars().all())

    from math import ceil
    pages = ceil(total / size) if size > 0 else 0

    return PaginatedNotifications(
        items=[NotificationResponse.model_validate(n) for n in notifications],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /{notification_id}/read
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark a notification as read",
)
async def mark_as_read(
    notification_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> NotificationResponse:
    """Mark a single notification as read. The notification must belong to the current user."""
    stmt = (
        update(Notification)
        .where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
        .values(is_read=True)
        .returning(Notification)
    )
    result = await db.execute(stmt)
    await db.commit()

    updated = result.scalar_one_or_none()
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    return NotificationResponse.model_validate(updated)


# ─────────────────────────────────────────────────────────────────────────────
# POST /mark-all-read
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/mark-all-read",
    status_code=status.HTTP_200_OK,
    summary="Mark all unread notifications as read",
)
async def mark_all_read(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Mark every unread notification for the authenticated user as read."""
    stmt = (
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,  # noqa: E712
        )
        .values(is_read=True)
    )
    result = await db.execute(stmt)
    await db.commit()

    updated_count = result.rowcount
    logger.info("Marked %d notifications as read for user %s", updated_count, current_user.id)
    return {"message": f"Marked {updated_count} notification(s) as read."}


# ─────────────────────────────────────────────────────────────────────────────
# GET /unread-count
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/unread-count",
    status_code=status.HTTP_200_OK,
    summary="Get the count of unread notifications",
)
async def unread_count(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Return the number of unread notifications for the authenticated user."""
    result = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,  # noqa: E712
        )
    )
    count: int = result.scalar_one() or 0
    return {"count": count}
