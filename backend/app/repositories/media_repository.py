"""Media lookup operations scoped to an owner."""

import uuid

from sqlalchemy import select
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
