"""
User repository – async CRUD + domain-specific queries for User model.
"""

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User
from app.infrastructure.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class UserRepository(BaseRepository[User]):
    """Async repository for User entities."""

    model = User

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ------------------------------------------------------------------ #
    # Domain-specific queries                                              #
    # ------------------------------------------------------------------ #

    async def get_by_email(self, email: str) -> Optional[User]:
        """Fetch a user by their unique email address."""
        stmt = select(User).where(User.email == email.lower().strip())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_users_by_role(
        self,
        role: str,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[User], int]:
        """
        Return a paginated list of users filtered by *role*.

        Returns:
            (items, total)
        """
        offset = (page - 1) * size

        count_stmt = select(func.count()).select_from(User).where(User.role == role)
        total: int = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(User)
            .where(User.role == role)
            .order_by(User.created_at.desc())
            .offset(offset)
            .limit(size)
        )
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())
        return items, total

    async def update_last_login(self, user_id: UUID) -> None:
        """Update the last_login timestamp for the given user."""
        now = datetime.now(tz=timezone.utc)
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(last_login=now, updated_at=now)
        )
        await self.session.execute(stmt)
        await self.session.commit()
        logger.debug("Updated last_login for user %s", user_id)

    async def search_users(
        self,
        query: str,
        role: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[User], int]:
        """
        Full-text search across full_name and email.

        Optionally filter by *role*. Returns (items, total).
        """
        offset = (page - 1) * size
        search_pattern = f"%{query.strip()}%"

        base_filter = or_(
            User.full_name.ilike(search_pattern),
            User.email.ilike(search_pattern),
        )

        count_stmt = select(func.count()).select_from(User).where(base_filter)
        if role:
            count_stmt = count_stmt.where(User.role == role)
        total: int = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(User)
            .where(base_filter)
            .order_by(User.full_name.asc())
            .offset(offset)
            .limit(size)
        )
        if role:
            stmt = stmt.where(User.role == role)
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())
        return items, total

    async def deactivate_user(self, user_id: UUID) -> None:
        """Soft-deactivate a user account."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_active=False, updated_at=datetime.now(tz=timezone.utc))
        )
        await self.session.execute(stmt)
        await self.session.commit()
        logger.info("Deactivated user %s", user_id)

    async def verify_user(self, user_id: UUID) -> None:
        """Mark a user\'s email as verified."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_verified=True, updated_at=datetime.now(tz=timezone.utc))
        )
        await self.session.execute(stmt)
        await self.session.commit()
        logger.info("Verified user %s", user_id)
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 7 – app/infrastructure/repositories/resume_repository.py