"""
Generic async base repository using SQLAlchemy 2.0 async patterns.
"""

import logging
import math
from typing import Any, Generic, Optional, Type, TypeVar
from uuid import UUID

from sqlalchemy import func, select, update, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """
    Generic async CRUD repository.

    Subclasses must define the class-level `model` attribute:

        class UserRepository(BaseRepository[User]):
            model = User
            ...
    """

    model: Type[T]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ------------------------------------------------------------------ #
    # Read helpers                                                         #
    # ------------------------------------------------------------------ #

    async def get_by_id(self, id: UUID) -> Optional[T]:
        """Return a single record by primary key, or None."""
        stmt = select(self.model).where(self.model.id == id)  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[T], int]:
        """
        Return a page of records and the total count.

        Returns:
            (items, total)
        """
        offset = (page - 1) * size

        count_stmt = select(func.count()).select_from(self.model)  # type: ignore[arg-type]
        total_result = await self.session.execute(count_stmt)
        total: int = total_result.scalar_one()

        stmt = select(self.model).offset(offset).limit(size)  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    # ------------------------------------------------------------------ #
    # Write helpers                                                        #
    # ------------------------------------------------------------------ #

    async def create(self, obj: T) -> T:
        """Persist a new model instance and return it with DB-generated fields."""
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        logger.debug("Created %s id=%s", self.model.__name__, getattr(obj, "id", "?"))
        return obj

    async def update(self, id: UUID, data: dict[str, Any]) -> Optional[T]:
        """
        Apply a partial update to a record identified by *id*.

        Returns the updated instance, or None if not found.
        """
        stmt = (
            update(self.model)  # type: ignore[arg-type]
            .where(self.model.id == id)  # type: ignore[attr-defined]
            .values(**data)
            .returning(self.model)  # type: ignore[attr-defined]
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        row = result.scalar_one_or_none()
        if row:
            await self.session.refresh(row)
        return row

    async def delete(self, id: UUID) -> bool:
        """Delete record by primary key. Returns True if a row was deleted."""
        stmt = delete(self.model).where(self.model.id == id)  # type: ignore[attr-defined, arg-type]
        result = await self.session.execute(stmt)
        await self.session.commit()
        deleted = result.rowcount > 0
        if deleted:
            logger.debug("Deleted %s id=%s", self.model.__name__, id)
        return deleted

    # ------------------------------------------------------------------ #
    # Aggregate helpers                                                    #
    # ------------------------------------------------------------------ #

    async def count(self, **filters: Any) -> int:
        """Count rows matching equality *filters*."""
        stmt = select(func.count()).select_from(self.model)  # type: ignore[arg-type]
        conditions = [
            getattr(self.model, k) == v  # type: ignore[attr-defined]
            for k, v in filters.items()
        ]
        if conditions:
            stmt = stmt.where(and_(*conditions))
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def exists(self, **filters: Any) -> bool:
        """Return True if at least one row matches equality *filters*."""
        return (await self.count(**filters)) > 0

    # ------------------------------------------------------------------ #
    # Pagination utility                                                   #
    # ------------------------------------------------------------------ #

    @staticmethod
    def calculate_pages(total: int, size: int) -> int:
        """Return total number of pages given *total* records and page *size*."""
        if size <= 0:
            return 0
        return math.ceil(total / size)
'''

# ────────────────────────────────────────────────────────────────────────────
# FILE 6 – app/infrastructure/repositories/user_repository.py