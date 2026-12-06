"""Story use-case boundary. Generation is intentionally delegated to a future worker."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.story_repository import StoryRepository


class StoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.stories = StoryRepository(session)
