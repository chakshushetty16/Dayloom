"""Media lookup operations scoped to an owner."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import MediaAsset


class MediaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_owned(self, media_id: uuid.UUID, user_id: uuid.UUID) -> MediaAsset | None:
        statement = select(MediaAsset).where(
            MediaAsset.id == media_id, MediaAsset.user_id == user_id
        )
        return await self.session.scalar(statement)

    async def get_by_idempotency_key(self, user_id: uuid.UUID, key: str) -> MediaAsset | None:
        statement = select(MediaAsset).where(
            MediaAsset.user_id == user_id, MediaAsset.idempotency_key == key
        )
        return await self.session.scalar(statement)

    async def list_owned(
        self,
        user_id: uuid.UUID,
        *,
        offset: int,
        limit: int,
        category: str | None = None,
        status: str | None = None,
        captured_from: date | None = None,
        captured_to: date | None = None,
    ) -> tuple[list[MediaAsset], int]:
        statement = select(MediaAsset).where(MediaAsset.user_id == user_id)
        if category:
            statement = statement.where(MediaAsset.category == category)
        if status:
            statement = statement.where(MediaAsset.processing_status == status)
        if captured_from:
            statement = statement.where(func.date(MediaAsset.captured_at) >= captured_from)
        if captured_to:
            statement = statement.where(func.date(MediaAsset.captured_at) <= captured_to)
        total = (
            await self.session.scalar(select(func.count()).select_from(statement.subquery())) or 0
        )
        rows = await self.session.scalars(
            statement.order_by(MediaAsset.created_at.desc()).offset(offset).limit(limit)
        )
        return list(rows), total
