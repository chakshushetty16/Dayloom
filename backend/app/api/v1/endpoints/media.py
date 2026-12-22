"""Authenticated, owner-scoped Drive-backed media endpoints."""

from datetime import date
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.background import BackgroundTask

from app.api.dependencies import get_current_user
from app.core.config import Settings, get_settings
from app.core.csrf import require_csrf
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.media import MediaPage, MediaRead
from app.services.media_service import (
    MediaService,
    ProcessingDispatcher,
    ProcessingUnavailable,
)

router = APIRouter(prefix="/media", tags=["media"])


class DeferredMediaDispatcher:
    """Refuses to claim processing exists until a real worker task is configured."""

    async def dispatch(self, *, user_id: UUID, media_id: UUID) -> None:
        raise ProcessingUnavailable("No media processor is registered")


def _service(session: AsyncSession, settings: Settings) -> MediaService:
    return MediaService(session, settings)


@router.post(
    "/upload", response_model=MediaRead, status_code=201, dependencies=[Depends(require_csrf)]
)
async def upload_media(
    file: UploadFile = File(...),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", max_length=128),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    if idempotency_key is not None and (len(idempotency_key) < 8 or not idempotency_key.isascii()):
        raise HTTPException(
            status_code=400, detail="Idempotency-Key must be 8-128 ASCII characters"
        )
    asset = await _service(session, settings).upload(
        user_id=user.id, file=file, idempotency_key=idempotency_key
    )
    return asset


@router.get("", response_model=MediaPage)
async def list_media(
    category: str | None = Query(default=None, pattern="^(photo|video|audio)$"),
    processing_status: str | None = Query(
        default=None, pattern="^(uploaded|processing|processed|failed)$"
    ),
    captured_from: date | None = None,
    captured_to: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    if captured_from and captured_to and captured_from > captured_to:
        raise HTTPException(status_code=422, detail="captured_from must be before captured_to")
    items, total = await _service(session, settings).list_media(
        user.id,
        page=page,
        page_size=page_size,
        category=category,
        status=processing_status,
        captured_from=captured_from,
        captured_to=captured_to,
    )
    return MediaPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{media_id}", response_model=MediaRead)
async def get_media(
    media_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    return await _service(session, settings).get_owned(user.id, media_id)


@router.get("/{media_id}/preview")
async def preview_media(
    media_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    service = _service(session, settings)
    asset = await service.get_owned(user.id, media_id)
    stream = await service.get_preview(user.id, media_id)
    return StreamingResponse(
        stream,
        media_type=asset.mime_type,
        headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{quote(asset.original_filename)}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
        background=BackgroundTask(stream.close),
    )


@router.delete("/{media_id}", status_code=204, dependencies=[Depends(require_csrf)])
async def delete_media(
    media_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await _service(session, settings).delete(user.id, media_id)


@router.post("/{media_id}/retry", status_code=202, dependencies=[Depends(require_csrf)])
async def retry_media(
    media_id: UUID,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    dispatcher: ProcessingDispatcher = getattr(
        request.app.state, "media_processing_dispatcher", DeferredMediaDispatcher()
    )
    await _service(session, settings).retry(user.id, media_id, dispatcher)
    return {"media_id": media_id, "status": "queued"}
