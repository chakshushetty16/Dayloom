"""Journal use-case boundary."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.memory_repository import MemoryRepository


class MemoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.collections = MemoryRepository(session)
