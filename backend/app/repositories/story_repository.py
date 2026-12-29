"""Story, revision, and generation-job persistence scoped to the authenticated owner."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import GenerationJob
from app.models.story import Story, StoryRevision


class StoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_owned(self, story_id: uuid.UUID, user_id: uuid.UUID) -> Story | None:
        statement = select(Story).where(Story.id == story_id, Story.user_id == user_id)
        return await self.session.scalar(statement)

    async def list_owned(
        self,
        user_id: uuid.UUID,
        *,
        memory_item_id: uuid.UUID | None = None,
        collection_id: uuid.UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[Story], int]:
        filters = [Story.user_id == user_id]
        if memory_item_id is not None:
            filters.append(Story.memory_item_id == memory_item_id)
        if collection_id is not None:
            filters.append(Story.collection_id == collection_id)
        if status is not None:
            filters.append(Story.status == status)

        total = await self.session.scalar(select(func.count(Story.id)).where(*filters)) or 0
        statement = (
            select(Story)
            .where(*filters)
            .order_by(Story.updated_at.desc(), Story.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.session.scalars(statement)).all())
        return items, int(total)

    async def add(self, story: Story) -> Story:
        self.session.add(story)
        await self.session.flush()
        return story

    async def delete(self, story: Story) -> None:
        await self.session.delete(story)
        await self.session.flush()

    async def next_revision_version(self, story_id: uuid.UUID) -> int:
        current_max = await self.session.scalar(
            select(func.max(StoryRevision.version)).where(StoryRevision.story_id == story_id)
        )
        return int(current_max or 0) + 1

    async def add_revision(self, revision: StoryRevision) -> StoryRevision:
        self.session.add(revision)
        await self.session.flush()
        return revision

    async def list_revisions(self, story_id: uuid.UUID) -> list[StoryRevision]:
        statement = (
            select(StoryRevision)
            .where(StoryRevision.story_id == story_id)
            .order_by(StoryRevision.version.desc())
        )
        return list((await self.session.scalars(statement)).all())

    async def get_revision(
        self, story_id: uuid.UUID, revision_id: uuid.UUID
    ) -> StoryRevision | None:
        statement = select(StoryRevision).where(
            StoryRevision.id == revision_id, StoryRevision.story_id == story_id
        )
        return await self.session.scalar(statement)

    async def get_owned_job(self, job_id: uuid.UUID, user_id: uuid.UUID) -> GenerationJob | None:
        statement = select(GenerationJob).where(
            GenerationJob.id == job_id, GenerationJob.user_id == user_id
        )
        return await self.session.scalar(statement)

    async def get_job_by_idempotency_key(
        self, user_id: uuid.UUID, idempotency_key: str
    ) -> GenerationJob | None:
        statement = select(GenerationJob).where(
            GenerationJob.user_id == user_id,
            GenerationJob.idempotency_key == idempotency_key,
        )
        return await self.session.scalar(statement)

    async def add_job(self, job: GenerationJob) -> GenerationJob:
        self.session.add(job)
        await self.session.flush()
        return job
