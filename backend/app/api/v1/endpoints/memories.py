"""Authenticated collection, memory, media, question and timeline APIs."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.csrf import require_csrf
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.memory import (
    AnswerPut,
    AnswerRead,
    AttachMedia,
    CollectionCreate,
    CollectionPage,
    CollectionRead,
    CollectionUpdate,
    MediaReference,
    MemoryCreate,
    MemoryPage,
    MemoryRead,
    MemoryUpdate,
    QuestionAnswerRead,
    QuestionCreate,
    QuestionRead,
    QuestionUpdate,
    ReorderMedia,
)
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memories", tags=["memories"])


def _service(session: AsyncSession) -> MemoryService:
    return MemoryService(session)


@router.post(
    "/collections",
    response_model=CollectionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    summary="Create a journal collection",
)
async def create_collection(
    body: CollectionCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).create_collection(user.id, body)


@router.get("/collections", response_model=CollectionPage, summary="List journal collections")
async def list_collections(
    collection_type: str | None = Query(default=None, pattern="^(day|week|month|trip)$"),
    start_date: date | None = None,
    end_date: date | None = None,
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    _validate_date_filter(start_date, end_date)
    items, total = await _service(session).list_collections(
        user.id,
        kind=collection_type,
        date_from=start_date,
        date_to=end_date,
        search=q,
        page=page,
        page_size=page_size,
    )
    return CollectionPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/collections/{collection_id}", response_model=CollectionRead)
async def get_collection(
    collection_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).get_collection(user.id, collection_id)


@router.patch(
    "/collections/{collection_id}",
    response_model=CollectionRead,
    dependencies=[Depends(require_csrf)],
)
async def update_collection(
    collection_id: uuid.UUID,
    body: CollectionUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).update_collection(user.id, collection_id, body)


@router.delete(
    "/collections/{collection_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
async def delete_collection(
    collection_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    await _service(session).delete_collection(user.id, collection_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/items",
    response_model=MemoryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    summary="Create a standalone or collected memory",
)
async def create_memory(
    body: MemoryCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).create_memory(user.id, body)


@router.get("/items", response_model=MemoryPage, summary="List the current user's memories")
async def list_memories(
    memory_date: date | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    collection_id: uuid.UUID | None = None,
    collection_type: str | None = Query(default=None, pattern="^(day|week|month|trip)$"),
    media_type: str | None = Query(default=None, pattern="^(photo|video|audio)$"),
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    if memory_date:
        if date_from and date_from != memory_date or date_to and date_to != memory_date:
            raise HTTPException(
                status_code=422, detail="memory_date cannot be combined with a different date range"
            )
        date_from = date_to = memory_date
    _validate_date_filter(date_from, date_to)
    items, total = await _service(session).list_memories(
        user.id,
        date_from=date_from,
        date_to=date_to,
        collection_id=collection_id,
        collection_type=collection_type,
        media_type=media_type,
        search=q,
        page=page,
        page_size=page_size,
    )
    return MemoryPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/timeline", response_model=MemoryPage, summary="Read the journal timeline")
async def get_timeline(
    date_from: date | None = None,
    date_to: date | None = None,
    collection_id: uuid.UUID | None = None,
    collection_type: str | None = Query(default=None, pattern="^(day|week|month|trip)$"),
    media_type: str | None = Query(default=None, pattern="^(photo|video|audio)$"),
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    _validate_date_filter(date_from, date_to)
    items, total = await _service(session).list_memories(
        user.id,
        date_from=date_from,
        date_to=date_to,
        collection_id=collection_id,
        collection_type=collection_type,
        media_type=media_type,
        search=q,
        page=page,
        page_size=page_size,
    )
    return MemoryPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/items/{memory_id}", response_model=MemoryRead)
async def get_memory(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).get_memory(user.id, memory_id)


@router.patch("/items/{memory_id}", response_model=MemoryRead, dependencies=[Depends(require_csrf)])
async def update_memory(
    memory_id: uuid.UUID,
    body: MemoryUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).update_memory(user.id, memory_id, body)


@router.delete(
    "/items/{memory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
async def delete_memory(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    await _service(session).delete_memory(user.id, memory_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/items/{memory_id}/media",
    response_model=list[MediaReference],
    dependencies=[Depends(require_csrf)],
)
async def attach_media(
    memory_id: uuid.UUID,
    body: AttachMedia,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).attach_media(user.id, memory_id, body.media_ids)


@router.get("/items/{memory_id}/media", response_model=list[MediaReference])
async def list_memory_media(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).list_memory_media(user.id, memory_id)


@router.patch(
    "/items/{memory_id}/media/reorder",
    response_model=list[MediaReference],
    dependencies=[Depends(require_csrf)],
)
async def reorder_media(
    memory_id: uuid.UUID,
    body: ReorderMedia,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).reorder_media(user.id, memory_id, body.media_ids)


@router.delete(
    "/items/{memory_id}/media/{media_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
async def detach_media(
    memory_id: uuid.UUID,
    media_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    await _service(session).detach_media(user.id, memory_id, media_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/items/{memory_id}/questions",
    response_model=QuestionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
async def create_question(
    memory_id: uuid.UUID,
    body: QuestionCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).create_question(user.id, memory_id, body)


@router.get("/items/{memory_id}/questions", response_model=list[QuestionRead])
async def list_questions(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).list_questions(user.id, memory_id)


@router.patch(
    "/questions/{question_id}", response_model=QuestionRead, dependencies=[Depends(require_csrf)]
)
async def update_question(
    question_id: uuid.UUID,
    body: QuestionUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).update_question(user.id, question_id, body)


@router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
async def delete_question(
    question_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    await _service(session).delete_question(user.id, question_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/questions/{question_id}/answer",
    response_model=AnswerRead,
    dependencies=[Depends(require_csrf)],
)
async def put_answer(
    question_id: uuid.UUID,
    body: AnswerPut,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).put_answer(
        user.id, question_id, body.answer_text, body.answer_data
    )


@router.get("/items/{memory_id}/answers", response_model=list[QuestionAnswerRead])
async def list_answers(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await _service(session).list_answers(user.id, memory_id)


def _validate_date_filter(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="start date must be on or before end date")
