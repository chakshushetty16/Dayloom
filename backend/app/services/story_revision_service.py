"""Story revision history and safe restoration service."""

import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.story import Story, StoryRevision
from app.repositories.story_repository import StoryRepository
from app.schemas.story import StoryContent


class StoryRevisionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.stories = StoryRepository(session)

    async def create_revision(
        self,
        story: Story,
        *,
        change_type: str,
        provider: str | None = None,
        model: str | None = None,
    ) -> StoryRevision:
        version = await self.stories.next_revision_version(story.id)
        plain_text = story.plain_text
        if not plain_text and isinstance(story.content, dict):
            try:
                plain_text = StoryContent.model_validate(story.content).to_plain_text()
            except ValueError:
                plain_text = None

        revision = StoryRevision(
            story_id=story.id,
            version=version,
            content=dict(story.content or {}),
            plain_text=plain_text,
            change_type=change_type,
            provider=provider,
            model=model,
        )
        return await self.stories.add_revision(revision)

    async def list_revisions(
        self, user_id: uuid.UUID, story_id: uuid.UUID
    ) -> list[StoryRevision]:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")
        return await self.stories.list_revisions(story.id)

    async def restore_revision(
        self, user_id: uuid.UUID, story_id: uuid.UUID, revision_id: uuid.UUID
    ) -> Story:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")
        revision = await self.stories.get_revision(story.id, revision_id)
        if revision is None:
            raise HTTPException(status_code=404, detail="Story revision not found")

        content = StoryContent.model_validate(revision.content)
        story.title = content.title
        story.content = content.model_dump()
        story.plain_text = content.to_plain_text()
        story.provider = revision.provider
        story.model = revision.model
        story.status = "draft"

        await self.create_revision(
            story,
            change_type="restored",
            provider=revision.provider,
            model=revision.model,
        )
        await self.session.commit()
        await self.session.refresh(story)
        return story
