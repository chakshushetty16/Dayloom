"""Story generation, editing, regeneration, and job lifecycle service."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.integrations.ai.base import (
    AIConsentRequiredError,
    AIGenerationResult,
    AIInvalidOutputError,
    AIProvider,
    AIProviderError,
    AIProviderNotConfigured,
    AIProviderTimeout,
)
from app.integrations.ai.prompts import (
    TRUTHFULNESS_SYSTEM_PROMPT,
    build_improve_section_prompt,
    build_story_user_prompt,
)
from app.integrations.ai.registry import ensure_external_consent, get_ai_provider
from app.models.job import GenerationJob
from app.models.story import Story
from app.repositories.story_repository import StoryRepository
from app.schemas.story import (
    AIProviderStatusRead,
    ImproveSectionRequest,
    StoryContent,
    StoryCreateDraftRequest,
    StoryGenerateRequest,
    StoryRegenerateRequest,
    StorySection,
    StoryUpdateRequest,
)
from app.services.story_context_service import StoryContextService
from app.services.story_revision_service import StoryRevisionService

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def _raise_for_ai_error(exc: AIProviderError) -> None:
    if isinstance(exc, AIProviderNotConfigured):
        raise HTTPException(status_code=503, detail=exc.message) from exc
    if isinstance(exc, AIConsentRequiredError):
        raise HTTPException(status_code=403, detail=exc.message) from exc
    if isinstance(exc, AIProviderTimeout):
        raise HTTPException(status_code=504, detail=exc.message) from exc
    if isinstance(exc, AIInvalidOutputError):
        raise HTTPException(status_code=502, detail=exc.message) from exc
    raise HTTPException(status_code=502, detail=exc.message) from exc


class StoryService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        *,
        provider: AIProvider | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.stories = StoryRepository(session)
        self.context_service = StoryContextService(
            session, max_context_chars=settings.ai_max_context_chars
        )
        self.revisions = StoryRevisionService(session)
        self._provider_override = provider

    def _resolve_provider(self) -> AIProvider:
        if self._provider_override is not None:
            return self._provider_override
        return get_ai_provider(self.settings)

    async def get_ai_status(self) -> AIProviderStatusRead:
        try:
            provider = self._resolve_provider()
        except AIProviderNotConfigured as exc:
            return AIProviderStatusRead(
                configured=False,
                healthy=False,
                provider=(self.settings.ai_provider or "").strip(),
                model=(self.settings.ai_model or "").strip(),
                is_external=False,
                consent_required=self.settings.ai_external_consent_required,
                execution_mode=self.settings.story_job_execution_mode,
                detail=exc.message,
            )

        status = await provider.health_check()
        return AIProviderStatusRead(
            configured=status.configured,
            healthy=status.healthy,
            provider=status.provider,
            model=status.model,
            is_external=status.is_external,
            consent_required=status.is_external and self.settings.ai_external_consent_required,
            execution_mode=self.settings.story_job_execution_mode,
            detail=status.detail,
        )

    async def preview_context(
        self,
        user_id: uuid.UUID,
        *,
        memory_item_id: uuid.UUID | None = None,
        collection_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        if bool(memory_item_id) == bool(collection_id):
            raise HTTPException(
                status_code=422, detail="Provide exactly one of memory_item_id or collection_id"
            )
        if memory_item_id is not None:
            return await self.context_service.build_for_memory(user_id, memory_item_id)
        return await self.context_service.build_for_collection(user_id, collection_id)

    async def create_draft(self, user_id: uuid.UUID, payload: StoryCreateDraftRequest) -> Story:
        if payload.memory_item_id is not None:
            await self.context_service.build_for_memory(user_id, payload.memory_item_id)
        if payload.collection_id is not None:
            await self.context_service.build_for_collection(user_id, payload.collection_id)

        story = Story(
            user_id=user_id,
            memory_item_id=payload.memory_item_id,
            collection_id=payload.collection_id,
            title=payload.title,
            story_type=payload.story_type,
            content=payload.content.model_dump(),
            plain_text=payload.content.to_plain_text(),
            tone=payload.tone,
            narration_style=payload.narration_style,
            length=payload.length,
            language=payload.language,
            status="draft",
            generation_metadata={"source": "manual_draft"},
        )
        await self.stories.add(story)
        await self.revisions.create_revision(story, change_type="manual_edit")
        await self.session.commit()
        await self.session.refresh(story)
        return story

    async def generate_story(
        self, user_id: uuid.UUID, payload: StoryGenerateRequest
    ) -> tuple[Story, GenerationJob]:
        if payload.idempotency_key:
            existing_job = await self.stories.get_job_by_idempotency_key(
                user_id, payload.idempotency_key
            )
            if existing_job is not None:
                story_id = (existing_job.result or {}).get("story_id")
                if story_id:
                    existing_story = await self.stories.get_owned(uuid.UUID(story_id), user_id)
                    if existing_story is not None:
                        return existing_story, existing_job
                raise HTTPException(
                    status_code=409,
                    detail="A generation request with this idempotency key already exists.",
                )

        if payload.memory_item_id is not None:
            context = await self.context_service.build_for_memory(user_id, payload.memory_item_id)
            initial_title = context["memory"]["title"]
        else:
            assert payload.collection_id is not None
            context = await self.context_service.build_for_collection(user_id, payload.collection_id)
            initial_title = context["collection"]["title"]

        try:
            provider = self._resolve_provider()
            ensure_external_consent(
                provider,
                self.settings,
                external_processing_consent=payload.external_processing_consent,
            )
        except AIProviderError as exc:
            _raise_for_ai_error(exc)

        job = GenerationJob(
            user_id=user_id,
            job_type="story_generation",
            status="queued",
            provider=provider.name,
            model=provider.model,
            idempotency_key=payload.idempotency_key,
            input_data={
                "memory_item_id": str(payload.memory_item_id) if payload.memory_item_id else None,
                "collection_id": str(payload.collection_id) if payload.collection_id else None,
                "story_type": payload.story_type,
                "tone": payload.tone,
                "narration_style": payload.narration_style,
                "length": payload.length,
                "language": payload.language,
                "external_processing_consent": payload.external_processing_consent,
            },
        )
        await self.stories.add_job(job)

        story = Story(
            user_id=user_id,
            memory_item_id=payload.memory_item_id,
            collection_id=payload.collection_id,
            title=initial_title,
            story_type=payload.story_type,
            content={},
            plain_text=None,
            tone=payload.tone,
            narration_style=payload.narration_style,
            length=payload.length,
            language=payload.language,
            status="generating",
            provider=provider.name,
            model=provider.model,
            generation_metadata={"job_id": str(job.id)},
        )
        await self.stories.add(story)
        job.result = {"story_id": str(story.id)}
        await self.session.commit()

        if self.settings.story_job_execution_mode == "manual":
            return story, job

        if self.settings.story_job_execution_mode == "celery":
            try:
                from app.workers.tasks.story_tasks import generate_story_task

                generate_story_task.delay(str(job.id), str(story.id), str(user_id))
            except Exception as exc:
                logger.warning("Story job dispatch failed for job_id=%s", job.id)
                job.status = "failed"
                job.error_message = "Background worker is unavailable."
                job.completed_at = _now()
                story.status = "failed"
                await self.session.commit()
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Story worker is unavailable. Configure Redis/Celery or set "
                        "STORY_JOB_EXECUTION_MODE=inline."
                    ),
                ) from exc
            return story, job

        # Inline execution: runs to completion honestly inside the request.
        await self.execute_generation_job(
            job=job,
            story=story,
            context=context,
            provider=provider,
            instructions=payload.instructions,
            change_type="generated",
        )
        await self.session.refresh(story)
        await self.session.refresh(job)
        return story, job

    async def execute_generation_job(
        self,
        *,
        job: GenerationJob,
        story: Story,
        context: dict[str, Any],
        provider: AIProvider,
        instructions: str | None = None,
        change_type: str = "generated",
    ) -> None:
        job.status = "running"
        job.started_at = _now()
        await self.session.commit()

        user_prompt = build_story_user_prompt(
            context=context,
            story_type=story.story_type,
            tone=story.tone,
            narration_style=story.narration_style,
            length=story.length,
            language=story.language,
            instructions=instructions,
        )
        try:
            result = await self._call_with_retries(
                lambda: provider.generate_structured_output(
                    system_prompt=TRUTHFULNESS_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    schema=StoryContent.model_json_schema(),
                )
            )
            content = self._validate_story_content(result)
        except AIProviderError as exc:
            logger.warning(
                "Story generation failed job_id=%s provider=%s model=%s retryable=%s",
                job.id,
                provider.name,
                provider.model,
                exc.retryable,
            )
            job.status = "failed"
            job.error_message = exc.message
            job.completed_at = _now()
            story.status = "failed"
            story.generation_metadata = {
                **(story.generation_metadata or {}),
                "job_id": str(job.id),
                "error": exc.message,
            }
            await self.session.commit()
            _raise_for_ai_error(exc)
            return

        story.title = content.title
        story.content = content.model_dump()
        story.plain_text = content.to_plain_text()
        story.status = "completed"
        story.provider = result.provider
        story.model = result.model
        story.generation_metadata = {
            "job_id": str(job.id),
            "usage": result.usage,
            "duration_ms": result.duration_ms,
            "generated_at": _now().isoformat(),
            "source_type": context.get("source_type"),
            "is_external_provider": provider.is_external,
        }
        await self.revisions.create_revision(
            story,
            change_type=change_type,
            provider=result.provider,
            model=result.model,
        )
        job.status = "completed"
        job.completed_at = _now()
        job.result = {
            "story_id": str(story.id),
            "duration_ms": result.duration_ms,
            "usage": result.usage,
        }
        await self.session.commit()

    async def regenerate_story(
        self, user_id: uuid.UUID, story_id: uuid.UUID, payload: StoryRegenerateRequest
    ) -> tuple[Story, GenerationJob]:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")

        if story.content and not payload.confirm_overwrite:
            raise HTTPException(
                status_code=409,
                detail="Regenerating replaces existing content. Set confirm_overwrite=true to proceed.",
            )

        if story.memory_item_id is not None:
            context = await self.context_service.build_for_memory(user_id, story.memory_item_id)
        elif story.collection_id is not None:
            context = await self.context_service.build_for_collection(user_id, story.collection_id)
        else:
            raise HTTPException(
                status_code=400,
                detail="This story is no longer linked to a memory or collection.",
            )

        try:
            provider = self._resolve_provider()
            ensure_external_consent(
                provider,
                self.settings,
                external_processing_consent=payload.external_processing_consent,
            )
        except AIProviderError as exc:
            _raise_for_ai_error(exc)

        if payload.story_type is not None:
            story.story_type = payload.story_type
        if payload.tone is not None:
            story.tone = payload.tone
        if payload.narration_style is not None:
            story.narration_style = payload.narration_style
        if payload.length is not None:
            story.length = payload.length
        if payload.language is not None:
            story.language = payload.language

        job = GenerationJob(
            user_id=user_id,
            job_type="story_regeneration",
            status="queued",
            provider=provider.name,
            model=provider.model,
            input_data={
                "story_id": str(story.id),
                "story_type": story.story_type,
                "tone": story.tone,
                "narration_style": story.narration_style,
                "length": story.length,
                "language": story.language,
            },
        )
        await self.stories.add_job(job)
        story.status = "generating"
        await self.session.commit()

        await self.execute_generation_job(
            job=job,
            story=story,
            context=context,
            provider=provider,
            instructions=payload.instructions,
            change_type="regenerated",
        )
        await self.session.refresh(story)
        await self.session.refresh(job)
        return story, job

    async def improve_section(
        self, user_id: uuid.UUID, story_id: uuid.UUID, payload: ImproveSectionRequest
    ) -> Story:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")

        try:
            content = StoryContent.model_validate(story.content)
        except ValidationError as exc:
            raise HTTPException(
                status_code=400, detail="Story has no valid structured content to improve."
            ) from exc

        target_index = next(
            (idx for idx, s in enumerate(content.sections) if s.id == payload.section_id), None
        )
        if target_index is None:
            raise HTTPException(status_code=404, detail="Story section not found")

        if story.memory_item_id is not None:
            context = await self.context_service.build_for_memory(user_id, story.memory_item_id)
        elif story.collection_id is not None:
            context = await self.context_service.build_for_collection(user_id, story.collection_id)
        else:
            context = {"source_type": "none", "note": "No linked memory source available."}

        try:
            provider = self._resolve_provider()
            ensure_external_consent(
                provider,
                self.settings,
                external_processing_consent=payload.external_processing_consent,
            )
        except AIProviderError as exc:
            _raise_for_ai_error(exc)

        prompt = build_improve_section_prompt(
            context=context,
            section=content.sections[target_index].model_dump(),
            tone=payload.tone or story.tone,
            narration_style=payload.narration_style or story.narration_style,
            language=payload.language or story.language,
            instruction=payload.instruction,
        )
        try:
            result = await self._call_with_retries(
                lambda: provider.generate_structured_output(
                    system_prompt=TRUTHFULNESS_SYSTEM_PROMPT,
                    user_prompt=prompt,
                    schema=StorySection.model_json_schema(),
                )
            )
            revised_section = StorySection.model_validate(
                {**(result.data or {}), "id": payload.section_id}
            )
        except AIProviderError as exc:
            _raise_for_ai_error(exc)
            raise
        except ValidationError as exc:
            raise HTTPException(
                status_code=502, detail="AI provider returned an invalid section payload."
            ) from exc

        updated_sections = list(content.sections)
        updated_sections[target_index] = revised_section
        updated_content = StoryContent(
            title=content.title, subtitle=content.subtitle, sections=updated_sections
        )
        story.content = updated_content.model_dump()
        story.plain_text = updated_content.to_plain_text()
        story.provider = result.provider
        story.model = result.model
        story.generation_metadata = {
            **(story.generation_metadata or {}),
            "last_section_improvement": {
                "section_id": payload.section_id,
                "provider": result.provider,
                "model": result.model,
                "duration_ms": result.duration_ms,
                "at": _now().isoformat(),
            },
        }
        await self.revisions.create_revision(
            story,
            change_type="section_improved",
            provider=result.provider,
            model=result.model,
        )
        await self.session.commit()
        await self.session.refresh(story)
        return story

    async def list_stories(
        self,
        user_id: uuid.UUID,
        *,
        memory_item_id: uuid.UUID | None = None,
        collection_id: uuid.UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[Story], int]:
        return await self.stories.list_owned(
            user_id,
            memory_item_id=memory_item_id,
            collection_id=collection_id,
            status=status,
            page=page,
            page_size=page_size,
        )

    async def get_story(self, user_id: uuid.UUID, story_id: uuid.UUID) -> Story:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")
        return story

    async def update_story(
        self, user_id: uuid.UUID, story_id: uuid.UUID, payload: StoryUpdateRequest
    ) -> Story:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")

        content_changed = False
        if payload.content is not None:
            story.content = payload.content.model_dump()
            story.plain_text = payload.content.to_plain_text()
            story.title = payload.title or payload.content.title
            content_changed = True
        elif payload.title is not None:
            story.title = payload.title
            if isinstance(story.content, dict) and story.content.get("sections"):
                updated = dict(story.content)
                updated["title"] = payload.title
                story.content = updated
                try:
                    story.plain_text = StoryContent.model_validate(updated).to_plain_text()
                except ValidationError:
                    pass
                content_changed = True

        if payload.tone is not None:
            story.tone = payload.tone
        if payload.narration_style is not None:
            story.narration_style = payload.narration_style
        if payload.length is not None:
            story.length = payload.length
        if payload.language is not None:
            story.language = payload.language
        if payload.status is not None:
            story.status = payload.status

        if content_changed:
            await self.revisions.create_revision(story, change_type="manual_edit")

        await self.session.commit()
        await self.session.refresh(story)
        return story

    async def delete_story(self, user_id: uuid.UUID, story_id: uuid.UUID) -> None:
        story = await self.stories.get_owned(story_id, user_id)
        if story is None:
            raise HTTPException(status_code=404, detail="Story not found")
        await self.stories.delete(story)
        await self.session.commit()

    async def get_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> GenerationJob:
        job = await self.stories.get_owned_job(job_id, user_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Generation job not found")
        return job

    @staticmethod
    def _validate_story_content(result: AIGenerationResult) -> StoryContent:
        if not isinstance(result.data, dict):
            raise AIInvalidOutputError("AI provider did not return structured story data.")
        try:
            return StoryContent.model_validate(result.data)
        except ValidationError as exc:
            raise AIInvalidOutputError(
                "AI provider returned a story that did not match the required schema."
            ) from exc

    async def _call_with_retries(self, factory) -> AIGenerationResult:
        attempts = self.settings.ai_max_retries + 1
        last_error: AIProviderError | None = None
        for attempt in range(attempts):
            try:
                return await factory()
            except AIProviderError as exc:
                last_error = exc
                if not exc.retryable or attempt >= attempts - 1:
                    raise
                await asyncio.sleep(0.2 * (attempt + 1))
        assert last_error is not None
        raise last_error
