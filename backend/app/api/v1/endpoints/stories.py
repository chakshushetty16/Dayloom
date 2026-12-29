"""Phase 4 personal story generation, editing, and revision endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import Settings, get_settings
from app.core.csrf import require_csrf
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.job import JobRead
from app.schemas.story import (
    AIProviderStatusRead,
    ImproveSectionRequest,
    StoryCreateDraftRequest,
    StoryGenerateRequest,
    StoryGenerationResponse,
    StoryPage,
    StoryRead,
    StoryRegenerateRequest,
    StoryRevisionRead,
    StoryUpdateRequest,
)
from app.services.story_service import StoryService

router = APIRouter(prefix="/stories", tags=["stories"])


def _service(request: Request, session: AsyncSession, settings: Settings) -> StoryService:
    provider = getattr(request.app.state, "ai_provider", None)
    return StoryService(session, settings, provider=provider)


@router.get("/ai/status", response_model=AIProviderStatusRead)
async def ai_status(
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    del user
    return await _service(request, session, settings).get_ai_status()


@router.get("/context")
async def preview_story_context(
    request: Request,
    memory_item_id: uuid.UUID | None = None,
    collection_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).preview_context(
        user.id,
        memory_item_id=memory_item_id,
        collection_id=collection_id,
    )


@router.post(
    "/draft",
    response_model=StoryRead,
    status_code=201,
    dependencies=[Depends(require_csrf)],
)
async def create_story_draft(
    payload: StoryCreateDraftRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).create_draft(user.id, payload)


@router.post(
    "/generate",
    response_model=StoryGenerationResponse,
    status_code=202,
    dependencies=[Depends(require_csrf)],
)
async def generate_story(
    payload: StoryGenerateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await limiter.check(request, f"story-generate:{user.id}", settings.ai_rate_limit_per_minute)
    story, job = await _service(request, session, settings).generate_story(user.id, payload)
    return StoryGenerationResponse(
        story=StoryRead.model_validate(story),
        job_id=job.id,
        job_status=job.status,
        provider=job.provider,
        model=job.model,
    )


@router.get("/jobs/{job_id}", response_model=JobRead)
async def get_story_job(
    job_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).get_job(user.id, job_id)


@router.get("", response_model=StoryPage)
async def list_stories(
    request: Request,
    memory_item_id: uuid.UUID | None = None,
    collection_id: uuid.UUID | None = None,
    status: str | None = Query(default=None, pattern="^(draft|generating|completed|failed)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    items, total = await _service(request, session, settings).list_stories(
        user.id,
        memory_item_id=memory_item_id,
        collection_id=collection_id,
        status=status,
        page=page,
        page_size=page_size,
    )
    return StoryPage(
        items=[StoryRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{story_id}", response_model=StoryRead)
async def get_story(
    story_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).get_story(user.id, story_id)


@router.patch("/{story_id}", response_model=StoryRead, dependencies=[Depends(require_csrf)])
async def update_story(
    story_id: uuid.UUID,
    payload: StoryUpdateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).update_story(user.id, story_id, payload)


@router.delete("/{story_id}", status_code=204, dependencies=[Depends(require_csrf)])
async def delete_story(
    story_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await _service(request, session, settings).delete_story(user.id, story_id)


@router.get("/{story_id}/revisions", response_model=list[StoryRevisionRead])
async def list_story_revisions(
    story_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).revisions.list_revisions(user.id, story_id)


@router.post(
    "/{story_id}/revisions/{revision_id}/restore",
    response_model=StoryRead,
    dependencies=[Depends(require_csrf)],
)
async def restore_story_revision(
    story_id: uuid.UUID,
    revision_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(request, session, settings).revisions.restore_revision(
        user.id, story_id, revision_id
    )


@router.post(
    "/{story_id}/regenerate",
    response_model=StoryGenerationResponse,
    status_code=202,
    dependencies=[Depends(require_csrf)],
)
async def regenerate_story(
    story_id: uuid.UUID,
    payload: StoryRegenerateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await limiter.check(request, f"story-generate:{user.id}", settings.ai_rate_limit_per_minute)
    story, job = await _service(request, session, settings).regenerate_story(
        user.id, story_id, payload
    )
    return StoryGenerationResponse(
        story=StoryRead.model_validate(story),
        job_id=job.id,
        job_status=job.status,
        provider=job.provider,
        model=job.model,
    )


@router.post(
    "/{story_id}/improve-section",
    response_model=StoryRead,
    dependencies=[Depends(require_csrf)],
)
async def improve_story_section(
    story_id: uuid.UUID,
    payload: ImproveSectionRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await limiter.check(request, f"story-generate:{user.id}", settings.ai_rate_limit_per_minute)
    return await _service(request, session, settings).improve_section(user.id, story_id, payload)
