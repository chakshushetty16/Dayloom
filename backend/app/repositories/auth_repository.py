"""Authentication session and one-time OAuth-state persistence."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession, OAuthState


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_state(self, state_hash: str, flow: str) -> OAuthState | None:
        result = await self.session.execute(
            select(OAuthState)
            .where(
                OAuthState.state_hash == state_hash,
                OAuthState.flow == flow,
                OAuthState.expires_at > datetime.now(UTC),
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_session(self, session_id: uuid.UUID, *, lock: bool = False) -> AuthSession | None:
        statement = select(AuthSession).where(AuthSession.id == session_id)
        if lock:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)
