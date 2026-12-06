"""Memory collection lookup operations scoped to an owner."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import MemoryCollection


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_owned(
        self, collection_id: uuid.UUID, user_id: uuid.UUID
    ) -> MemoryCollection | None:
        statement = select(MemoryCollection).where(
            MemoryCollection.id == collection_id, MemoryCollection.user_id == user_id
        )
        return await self.session.scalar(statement)
