"""Drive grants, one per Dayloom user."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.drive_connection import DriveConnection


class DriveRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_for_user(self, user_id) -> DriveConnection | None:
        return await self.session.scalar(
            select(DriveConnection).where(DriveConnection.user_id == user_id)
        )
