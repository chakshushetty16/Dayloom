"""Journal use cases and ownership-safe persistence operations."""

import calendar
import uuid
from datetime import date

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import MediaAsset
from app.models.memory import (
    MemoryAnswer,
    MemoryCollection,
    MemoryItem,
    MemoryItemMedia,
    MemoryQuestion,
)
from app.models.story import Story
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import (
    AnswerRead,
    CollectionCreate,
    CollectionRead,
    CollectionUpdate,
    MediaReference,
    MemoryCreate,
    MemoryRead,
    MemoryUpdate,
    QuestionCreate,
    QuestionRead,
    QuestionUpdate,
    _validate_collection_dates,
)


class MemoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = MemoryRepository(session)

    async def create_collection(self, user_id: uuid.UUID, data: CollectionCreate) -> CollectionRead:
        if not data.title.strip():
            raise HTTPException(status_code=422, detail="title must not be blank")
        end_date = _normal_end_date(data.collection_type, data.start_date, data.end_date)
        await self._check_cover_media(data.cover_media_id, user_id)
        collection = MemoryCollection(
            user_id=user_id,
            title=data.title.strip(),
            collection_type=data.collection_type,
            description=data.description,
            start_date=data.start_date,
            end_date=end_date,
            cover_media_id=data.cover_media_id,
        )
        self.session.add(collection)
        await self.session.commit()
        await self.session.refresh(collection)
        return _collection_read(collection)

    async def list_collections(self, user_id: uuid.UUID, **filters):
        page = filters.pop("page")
        page_size = filters.pop("page_size")
        rows, total = await self.repository.list_collections(
            user_id, offset=(page - 1) * page_size, limit=page_size, **filters
        )
        counts = await self.repository.collection_counts([row.id for row in rows])
        return [_collection_read(row, item_count=counts.get(row.id, 0)) for row in rows], total

    async def get_collection(self, user_id: uuid.UUID, collection_id: uuid.UUID):
        row = await self._collection(collection_id, user_id)
        counts = await self.repository.collection_counts([row.id])
        return _collection_read(row, item_count=counts.get(row.id, 0))

    async def update_collection(
        self, user_id: uuid.UUID, collection_id: uuid.UUID, data: CollectionUpdate
    ):
        collection = await self._collection(collection_id, user_id)
        changes = data.model_dump(exclude_unset=True)
        for required in ("title", "collection_type", "start_date"):
            if required in changes and changes[required] is None:
                raise HTTPException(status_code=422, detail=f"{required} cannot be null")
        values = {
            "collection_type": changes.get("collection_type", collection.collection_type),
            "start_date": changes.get("start_date", collection.start_date),
            "end_date": changes.get("end_date", collection.end_date),
        }
        if ("start_date" in changes or "collection_type" in changes) and "end_date" not in changes:
            if values["collection_type"] in {"day", "week", "month"}:
                values["end_date"] = None
        if values["start_date"] is None:
            raise HTTPException(status_code=422, detail="start_date is required")
        try:
            _validate_collection_dates(
                values["collection_type"], values["start_date"], values["end_date"]
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if "end_date" in changes or "collection_type" in changes or "start_date" in changes:
            values["end_date"] = _normal_end_date(
                values["collection_type"], values["start_date"], values["end_date"]
            )
            collection.end_date = values["end_date"]
        if "cover_media_id" in changes:
            await self._check_cover_media(changes["cover_media_id"], user_id)
        for key, value in changes.items():
            setattr(collection, key, value)
        await self.session.commit()
        await self.session.refresh(collection)
        counts = await self.repository.collection_counts([collection.id])
        return _collection_read(collection, item_count=counts.get(collection.id, 0))

    async def delete_collection(self, user_id: uuid.UUID, collection_id: uuid.UUID) -> None:
        collection = await self._collection(collection_id, user_id)
        # Memories become standalone; their media and item questions remain intact.
        question_ids = select(MemoryQuestion.id).where(
            MemoryQuestion.collection_id == collection.id
        )
        await self.session.execute(
            delete(MemoryAnswer).where(MemoryAnswer.question_id.in_(question_ids))
        )
        await self.session.execute(
            delete(MemoryQuestion).where(MemoryQuestion.collection_id == collection.id)
        )
        await self.session.execute(
            update(MemoryItem)
            .where(MemoryItem.collection_id == collection.id, MemoryItem.user_id == user_id)
            .values(collection_id=None)
        )
        await self.session.execute(
            update(Story).where(Story.collection_id == collection.id).values(collection_id=None)
        )
        await self.session.delete(collection)
        await self.session.commit()

    async def create_memory(self, user_id: uuid.UUID, data: MemoryCreate) -> MemoryRead:
        if not data.title.strip():
            raise HTTPException(status_code=422, detail="title must not be blank")
        await self._check_memory_collection(user_id, data.collection_id, data.memory_date)
        item = MemoryItem(
            user_id=user_id,
            collection_id=data.collection_id,
            title=data.title.strip(),
            description=data.description,
            notes=data.notes,
            memory_date=data.memory_date,
            started_at=data.started_at,
            ended_at=data.ended_at,
            location_name=data.location_name,
            metadata_json=data.metadata,
        )
        self.session.add(item)
        await self.session.commit()
        return await self.get_memory(user_id, item.id)

    async def list_memories(self, user_id: uuid.UUID, **filters):
        page = filters.pop("page")
        page_size = filters.pop("page_size")
        rows, total = await self.repository.list_memories(
            user_id, offset=(page - 1) * page_size, limit=page_size, **filters
        )
        return [_memory_read(row, user_id) for row in rows], total

    async def get_memory(self, user_id: uuid.UUID, memory_id: uuid.UUID) -> MemoryRead:
        item = await self.repository.get_memory(memory_id, user_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Memory not found")
        return _memory_read(item, user_id)

    async def update_memory(
        self, user_id: uuid.UUID, memory_id: uuid.UUID, data: MemoryUpdate
    ) -> MemoryRead:
        item = await self._memory(memory_id, user_id)
        changes = data.model_dump(exclude_unset=True)
        for required in ("title", "memory_date"):
            if required in changes and changes[required] is None:
                raise HTTPException(status_code=422, detail=f"{required} cannot be null")
        if "title" in changes and not changes["title"].strip():
            raise HTTPException(status_code=422, detail="title must not be blank")
        collection_id = changes.get("collection_id", item.collection_id)
        memory_date = changes.get("memory_date", item.memory_date)
        await self._check_memory_collection(user_id, collection_id, memory_date)
        started_at = changes.get("started_at", item.started_at)
        ended_at = changes.get("ended_at", item.ended_at)
        if started_at and ended_at and ended_at < started_at:
            raise HTTPException(status_code=422, detail="ended_at must be at or after started_at")
        for key, value in changes.items():
            setattr(item, "metadata_json" if key == "metadata" else key, value)
        await self.session.commit()
        return await self.get_memory(user_id, item.id)

    async def delete_memory(self, user_id: uuid.UUID, memory_id: uuid.UUID) -> None:
        item = await self.repository.get_memory_record(memory_id, user_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Memory not found")
        question_ids = select(MemoryQuestion.id).where(MemoryQuestion.memory_item_id == item.id)
        await self.session.execute(
            delete(MemoryAnswer).where(MemoryAnswer.question_id.in_(question_ids))
        )
        await self.session.execute(
            delete(MemoryQuestion).where(MemoryQuestion.memory_item_id == item.id)
        )
        await self.session.execute(
            delete(MemoryItemMedia).where(MemoryItemMedia.memory_item_id == item.id)
        )
        await self.session.delete(item)
        await self.session.commit()

    async def attach_media(
        self, user_id: uuid.UUID, memory_id: uuid.UUID, media_ids: list[uuid.UUID]
    ):
        item = await self._memory(memory_id, user_id)
        if len(set(media_ids)) != len(media_ids):
            raise HTTPException(status_code=422, detail="media_ids must not contain duplicates")
        rows = await self.session.scalars(
            select(MediaAsset).where(
                MediaAsset.id.in_(media_ids),
                MediaAsset.user_id == user_id,
                MediaAsset.processing_status == "uploaded",
            )
        )
        media_by_id = {row.id: row for row in rows}
        if len(media_by_id) != len(media_ids):
            raise HTTPException(
                status_code=404, detail="One or more uploaded media assets not found"
            )
        links = await self.repository.get_media_links(item.id)
        existing = {link.media_id for link in links}
        position = max((link.position for link in links), default=-1) + 1
        for media_id in media_ids:
            if media_id not in existing:
                self.session.add(
                    MemoryItemMedia(memory_item_id=item.id, media_id=media_id, position=position)
                )
                position += 1
        await self.session.commit()
        return await self.list_memory_media(user_id, item.id)

    async def list_memory_media(self, user_id: uuid.UUID, memory_id: uuid.UUID):
        item = await self._memory(memory_id, user_id)
        return [_media_reference(link) for link in await self.repository.get_media_links(item.id)]

    async def reorder_media(
        self, user_id: uuid.UUID, memory_id: uuid.UUID, media_ids: list[uuid.UUID]
    ):
        item = await self._memory(memory_id, user_id)
        links = await self.repository.get_media_links(item.id)
        if len(set(media_ids)) != len(media_ids) or set(media_ids) != {
            link.media_id for link in links
        }:
            raise HTTPException(
                status_code=422, detail="media_ids must list every attached media exactly once"
            )
        offset = len(links) + max((link.position for link in links), default=0) + 1
        await self.session.execute(
            update(MemoryItemMedia)
            .where(MemoryItemMedia.memory_item_id == item.id)
            .values(position=MemoryItemMedia.position + offset)
        )
        by_media = {link.media_id: link for link in links}
        for position, media_id in enumerate(media_ids):
            by_media[media_id].position = position
        await self.session.commit()
        return await self.list_memory_media(user_id, item.id)

    async def detach_media(
        self, user_id: uuid.UUID, memory_id: uuid.UUID, media_id: uuid.UUID
    ) -> None:
        item = await self._memory(memory_id, user_id)
        link = await self.session.scalar(
            select(MemoryItemMedia).where(
                MemoryItemMedia.memory_item_id == item.id, MemoryItemMedia.media_id == media_id
            )
        )
        if link is None:
            raise HTTPException(status_code=404, detail="Media association not found")
        await self.session.delete(link)
        await self.session.commit()

    async def create_question(
        self, user_id: uuid.UUID, memory_id: uuid.UUID, data: QuestionCreate
    ) -> QuestionRead:
        item = await self._memory(memory_id, user_id)
        if not data.question_text.strip():
            raise HTTPException(status_code=422, detail="question_text must not be blank")
        question = MemoryQuestion(
            memory_item_id=item.id,
            question=data.question_text.strip(),
            question_type=data.question_type,
            options=data.options,
            display_order=data.display_order,
            is_required=data.is_required,
        )
        self.session.add(question)
        await self.session.commit()
        await self.session.refresh(question)
        return _question_read(question)

    async def list_questions(self, user_id: uuid.UUID, memory_id: uuid.UUID):
        item = await self._memory(memory_id, user_id)
        return [_question_read(row) for row in await self.repository.list_questions(item.id)]

    async def update_question(
        self, user_id: uuid.UUID, question_id: uuid.UUID, data: QuestionUpdate
    ) -> QuestionRead:
        question = await self.repository.get_question(question_id, user_id)
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")
        changes = data.model_dump(exclude_unset=True)
        merged = {
            "question_text": changes.get("question_text", question.question),
            "question_type": changes.get("question_type", question.question_type),
            "options": changes.get("options", question.options),
            "display_order": changes.get("display_order", question.display_order),
            "is_required": changes.get("is_required", question.is_required),
        }
        try:
            QuestionCreate(**merged)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail="Invalid question configuration") from exc
        if "question_text" in changes and changes["question_text"] is not None:
            if not changes["question_text"].strip():
                raise HTTPException(status_code=422, detail="question_text must not be blank")
        if changes.keys() & {"question_type", "options"}:
            existing_answers = await self.session.scalars(
                select(MemoryAnswer).where(MemoryAnswer.question_id == question.id)
            )
            for answer in existing_answers:
                candidate = MemoryQuestion(
                    question_type=merged["question_type"], options=merged["options"]
                )
                try:
                    _validate_answer(candidate, answer.answer)
                except HTTPException as exc:
                    raise HTTPException(
                        status_code=409,
                        detail="Update or remove existing answers before changing this question",
                    ) from exc
        for key, value in changes.items():
            setattr(question, "question" if key == "question_text" else key, value)
        await self.session.commit()
        await self.session.refresh(question)
        return _question_read(question)

    async def delete_question(self, user_id: uuid.UUID, question_id: uuid.UUID):
        question = await self.repository.get_question(question_id, user_id)
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")
        await self.session.execute(
            delete(MemoryAnswer).where(MemoryAnswer.question_id == question.id)
        )
        await self.session.delete(question)
        await self.session.commit()

    async def put_answer(
        self, user_id: uuid.UUID, question_id: uuid.UUID, answer_text: str, answer_data: dict | None
    ) -> AnswerRead:
        answer_text = answer_text.strip()
        if not answer_text:
            raise HTTPException(status_code=422, detail="answer_text must not be blank")
        question = await self.repository.get_question(question_id, user_id)
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")
        _validate_answer(question, answer_text)
        answer = await self.repository.get_answer(question.id, user_id)
        if answer is None:
            answer = MemoryAnswer(question_id=question.id, user_id=user_id, answer=answer_text)
            self.session.add(answer)
        answer.answer = answer_text
        answer.answer_data = answer_data
        await self.session.commit()
        await self.session.refresh(answer)
        return _answer_read(answer)

    async def list_answers(self, user_id: uuid.UUID, memory_id: uuid.UUID):
        item = await self._memory(memory_id, user_id)
        result = []
        for question, answer in await self.repository.list_answers(item.id, user_id):
            result.append(
                {
                    "question": _question_read(question),
                    "answer": _answer_read(answer) if answer else None,
                }
            )
        return result

    async def _collection(self, collection_id: uuid.UUID, user_id: uuid.UUID):
        collection = await self.repository.get_collection(collection_id, user_id)
        if collection is None:
            raise HTTPException(status_code=404, detail="Collection not found")
        return collection

    async def _memory(self, memory_id: uuid.UUID, user_id: uuid.UUID):
        item = await self.repository.get_memory(memory_id, user_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Memory not found")
        return item

    async def _check_cover_media(self, media_id: uuid.UUID | None, user_id: uuid.UUID):
        if media_id is None:
            return
        media = await self.session.scalar(
            select(MediaAsset.id).where(MediaAsset.id == media_id, MediaAsset.user_id == user_id)
        )
        if media is None:
            raise HTTPException(status_code=404, detail="Cover media not found")

    async def _check_memory_collection(
        self, user_id: uuid.UUID, collection_id: uuid.UUID | None, memory_date: date
    ):
        if collection_id is None:
            return
        collection = await self._collection(collection_id, user_id)
        if collection.start_date and memory_date < collection.start_date:
            raise HTTPException(
                status_code=422, detail="memory_date is outside the collection range"
            )
        if collection.end_date and memory_date > collection.end_date:
            raise HTTPException(
                status_code=422, detail="memory_date is outside the collection range"
            )


def _normal_end_date(kind: str, start: date, end: date | None) -> date | None:
    if end is not None:
        return end
    if kind == "day":
        return start
    if kind == "week":
        return date.fromordinal(start.toordinal() + 6)
    if kind == "month":
        return date(start.year, start.month, calendar.monthrange(start.year, start.month)[1])
    return None


def _collection_read(collection: MemoryCollection, *, item_count: int = 0) -> CollectionRead:
    return CollectionRead(
        id=collection.id,
        title=collection.title,
        collection_type=collection.collection_type,
        description=collection.description,
        start_date=collection.start_date,
        end_date=collection.end_date,
        cover_media_id=collection.cover_media_id,
        created_at=collection.created_at,
        updated_at=collection.updated_at,
        item_count=item_count,
    )


def _media_reference(link: MemoryItemMedia) -> MediaReference:
    media = link.media
    return MediaReference(
        media_id=media.id,
        filename=media.original_filename,
        mime_type=media.mime_type,
        category=media.category,
        file_size=media.file_size,
        captured_at=media.captured_at,
        metadata=(media.metadata_record.metadata_json if media.metadata_record else {}),
        position=link.position,
        preview_url=f"/api/v1/media/{media.id}/preview",
    )


def _question_read(question: MemoryQuestion) -> QuestionRead:
    return QuestionRead(
        id=question.id,
        memory_item_id=question.memory_item_id,
        question_text=question.question,
        question_type=question.question_type,
        options=question.options,
        display_order=question.display_order,
        is_required=question.is_required,
        created_at=question.created_at,
        updated_at=question.updated_at,
    )


def _answer_read(answer: MemoryAnswer) -> AnswerRead:
    return AnswerRead(
        id=answer.id,
        question_id=answer.question_id,
        user_id=answer.user_id,
        answer_text=answer.answer,
        answer_data=answer.answer_data,
        created_at=answer.created_at,
        updated_at=answer.updated_at,
    )


def _memory_read(item: MemoryItem, user_id: uuid.UUID) -> MemoryRead:
    collection = _collection_read(item.collection) if item.collection else None
    links = sorted(item.media_links, key=lambda link: (link.position, str(link.id)))
    return MemoryRead(
        id=item.id,
        user_id=user_id,
        collection_id=item.collection_id,
        title=item.title,
        description=item.description,
        notes=item.notes,
        memory_date=item.memory_date,
        started_at=item.started_at,
        ended_at=item.ended_at,
        location_name=item.location_name,
        metadata=item.metadata_json or {},
        created_at=item.created_at,
        updated_at=item.updated_at,
        media=[_media_reference(link) for link in links],
        collection=collection,
        questions=[_question_read(question) for question in item.questions],
    )


def _validate_answer(question: MemoryQuestion, answer: str) -> None:
    if question.question_type == "date":
        try:
            date.fromisoformat(answer)
        except ValueError as exc:
            raise HTTPException(
                status_code=422, detail="Answer must be an ISO date (YYYY-MM-DD)"
            ) from exc
    elif question.question_type == "multiple_choice" and answer not in (question.options or []):
        raise HTTPException(status_code=422, detail="Answer must match one of the question options")
