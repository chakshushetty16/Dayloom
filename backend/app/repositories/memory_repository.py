"""Journal collection, memory and question queries scoped to an owner."""

import uuid
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.media import MediaAsset
from app.models.memory import (
    MemoryAnswer,
    MemoryCollection,
    MemoryItem,
    MemoryItemMedia,
    MemoryQuestion,
)


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_collection(self, collection_id: uuid.UUID, user_id: uuid.UUID):
        return await self.session.scalar(
            select(MemoryCollection).where(
                MemoryCollection.id == collection_id, MemoryCollection.user_id == user_id
            )
        )

    async def list_collections(
        self,
        user_id: uuid.UUID,
        *,
        offset: int,
        limit: int,
        kind: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
    ) -> tuple[list[MemoryCollection], int]:
        statement = select(MemoryCollection).where(MemoryCollection.user_id == user_id)
        if kind:
            statement = statement.where(MemoryCollection.collection_type == kind)
        if date_from:
            statement = statement.where(
                or_(MemoryCollection.end_date.is_(None), MemoryCollection.end_date >= date_from)
            )
        if date_to:
            statement = statement.where(
                or_(MemoryCollection.start_date.is_(None), MemoryCollection.start_date <= date_to)
            )
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    MemoryCollection.title.ilike(pattern),
                    MemoryCollection.description.ilike(pattern),
                )
            )
        total = (
            await self.session.scalar(
                select(func.count()).select_from(statement.order_by(None).subquery())
            )
            or 0
        )
        rows = await self.session.scalars(
            statement.order_by(
                MemoryCollection.start_date.desc().nullslast(),
                MemoryCollection.created_at.desc(),
                MemoryCollection.id,
            )
            .offset(offset)
            .limit(limit)
        )
        return list(rows), total

    async def collection_counts(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
        if not ids:
            return {}
        rows = await self.session.execute(
            select(MemoryItem.collection_id, func.count(MemoryItem.id))
            .where(MemoryItem.collection_id.in_(ids))
            .group_by(MemoryItem.collection_id)
        )
        return {collection_id: count for collection_id, count in rows}

    async def get_memory(self, memory_id: uuid.UUID, user_id: uuid.UUID) -> MemoryItem | None:
        statement = (
            select(MemoryItem)
            .where(MemoryItem.id == memory_id, MemoryItem.user_id == user_id)
            .options(
                selectinload(MemoryItem.collection),
                selectinload(MemoryItem.media_links)
                .selectinload(MemoryItemMedia.media)
                .selectinload(MediaAsset.metadata_record),
                selectinload(MemoryItem.questions),
            )
        )
        return await self.session.scalar(statement)

    async def get_memory_record(self, memory_id: uuid.UUID, user_id: uuid.UUID):
        return await self.session.scalar(
            select(MemoryItem).where(MemoryItem.id == memory_id, MemoryItem.user_id == user_id)
        )

    async def list_memories(
        self,
        user_id: uuid.UUID,
        *,
        offset: int,
        limit: int,
        date_from: date | None = None,
        date_to: date | None = None,
        collection_id: uuid.UUID | None = None,
        collection_type: str | None = None,
        media_type: str | None = None,
        search: str | None = None,
    ) -> tuple[list[MemoryItem], int]:
        statement = select(MemoryItem).where(MemoryItem.user_id == user_id)
        if date_from:
            statement = statement.where(MemoryItem.memory_date >= date_from)
        if date_to:
            statement = statement.where(MemoryItem.memory_date <= date_to)
        if collection_id:
            statement = statement.where(MemoryItem.collection_id == collection_id)
        if collection_type:
            statement = statement.join(
                MemoryCollection,
                (MemoryCollection.id == MemoryItem.collection_id)
                & (MemoryCollection.user_id == user_id),
            ).where(MemoryCollection.collection_type == collection_type)
        if media_type:
            statement = statement.where(
                select(MemoryItemMedia.id)
                .join(MediaAsset, MediaAsset.id == MemoryItemMedia.media_id)
                .where(
                    MemoryItemMedia.memory_item_id == MemoryItem.id,
                    MediaAsset.user_id == user_id,
                    MediaAsset.category == media_type,
                )
                .exists()
            )
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    MemoryItem.title.ilike(pattern),
                    MemoryItem.description.ilike(pattern),
                    MemoryItem.notes.ilike(pattern),
                    MemoryItem.location_name.ilike(pattern),
                )
            )
        count_statement = select(func.count()).select_from(statement.order_by(None).subquery())
        total = await self.session.scalar(count_statement) or 0
        rows = await self.session.scalars(
            statement.options(
                selectinload(MemoryItem.collection),
                selectinload(MemoryItem.media_links)
                .selectinload(MemoryItemMedia.media)
                .selectinload(MediaAsset.metadata_record),
                selectinload(MemoryItem.questions),
            )
            .order_by(
                MemoryItem.memory_date.asc(), MemoryItem.created_at.asc(), MemoryItem.id.asc()
            )
            .offset(offset)
            .limit(limit)
        )
        return list(rows), total

    async def get_media_links(self, memory_id: uuid.UUID) -> list[MemoryItemMedia]:
        rows = await self.session.scalars(
            select(MemoryItemMedia)
            .where(MemoryItemMedia.memory_item_id == memory_id)
            .options(selectinload(MemoryItemMedia.media).selectinload(MediaAsset.metadata_record))
            .order_by(MemoryItemMedia.position, MemoryItemMedia.created_at, MemoryItemMedia.id)
        )
        return list(rows)

    async def get_question(self, question_id: uuid.UUID, user_id: uuid.UUID):
        return await self.session.scalar(
            select(MemoryQuestion)
            .join(MemoryItem, MemoryItem.id == MemoryQuestion.memory_item_id)
            .where(MemoryQuestion.id == question_id, MemoryItem.user_id == user_id)
        )

    async def list_questions(self, memory_id: uuid.UUID):
        rows = await self.session.scalars(
            select(MemoryQuestion)
            .where(MemoryQuestion.memory_item_id == memory_id)
            .order_by(MemoryQuestion.display_order, MemoryQuestion.created_at, MemoryQuestion.id)
        )
        return list(rows)

    async def get_answer(self, question_id: uuid.UUID, user_id: uuid.UUID):
        return await self.session.scalar(
            select(MemoryAnswer).where(
                MemoryAnswer.question_id == question_id, MemoryAnswer.user_id == user_id
            )
        )

    async def list_answers(self, memory_id: uuid.UUID, user_id: uuid.UUID):
        rows = await self.session.execute(
            select(MemoryQuestion, MemoryAnswer)
            .outerjoin(
                MemoryAnswer,
                (MemoryAnswer.question_id == MemoryQuestion.id) & (MemoryAnswer.user_id == user_id),
            )
            .where(MemoryQuestion.memory_item_id == memory_id)
            .order_by(MemoryQuestion.display_order, MemoryQuestion.created_at, MemoryQuestion.id)
        )
        return list(rows)
