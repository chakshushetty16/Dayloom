"""Story lookup operations scoped to an owner."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.story import Story


class StoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_owned(self, story_id: uuid.UUID, user_id: uuid.UUID) -> Story | None:
        statement = select(Story).where(Story.id == story_id, Story.user_id == user_id)
        return await self.session.scalar(statement)
