"""Optional Celery task for asynchronous story generation."""

import asyncio
import logging
import uuid

from app.core.config import get_settings
from app.db.session import create_session_factory
from app.integrations.ai.registry import get_ai_provider
from app.services.story_service import StoryService
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _run_story_job(job_id: str, story_id: str, user_id: str) -> None:
    settings = get_settings()
    session_factory = create_session_factory(settings)
    if session_factory is None:
        raise RuntimeError("DATABASE_URL is not configured for the story worker")

    job_uuid = uuid.UUID(job_id)
    story_uuid = uuid.UUID(story_id)
    user_uuid = uuid.UUID(user_id)

    async with session_factory() as session:
        service = StoryService(session, settings)
        job = await service.stories.get_owned_job(job_uuid, user_uuid)
        story = await service.stories.get_owned(story_uuid, user_uuid)
        if job is None or story is None:
            logger.warning("Story task skipped because job or story was not found")
            return

        if story.memory_item_id is not None:
            context = await service.context_service.build_for_memory(
                user_uuid, story.memory_item_id
            )
        elif story.collection_id is not None:
            context = await service.context_service.build_for_collection(
                user_uuid, story.collection_id
            )
        else:
            job.status = "failed"
            job.error_message = "Story has no linked memory or collection."
            story.status = "failed"
            await session.commit()
            return

        provider = get_ai_provider(settings)
        await service.execute_generation_job(
            job=job,
            story=story,
            context=context,
            provider=provider,
            change_type="generated",
        )


@celery_app.task(name="dayloom.stories.generate_story")
def generate_story_task(job_id: str, story_id: str, user_id: str) -> None:
    asyncio.run(_run_story_job(job_id, story_id, user_id))
