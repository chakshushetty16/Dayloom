"""Google account linking and rotating Dayloom refresh-session use cases."""

import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decrypt_oauth_state,
    encrypt_oauth_state,
    generate_refresh_token,
    hash_secret,
)
from app.integrations.google.oauth import GoogleIdentity
from app.models.auth_session import AuthSession, OAuthState
from app.models.oauth_account import OAuthAccount
from app.models.user import User
from app.repositories.auth_repository import AuthRepository
from app.repositories.user_repository import UserRepository

OAUTH_STATE_TTL = timedelta(minutes=10)


class AccountConflict(RuntimeError):
    """The verified Google identity belongs to an email already used by another account."""


@dataclass(frozen=True)
class OAuthStateContext:
    nonce: str
    code_verifier: str
    user_id: uuid.UUID | None
    auth_session_id: uuid.UUID | None


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings):
        self.session = session
        self.settings = settings

    async def create_oauth_state(
        self,
        *,
        flow: str,
        user_id: uuid.UUID | None = None,
        auth_session_id: uuid.UUID | None = None,
    ) -> tuple[str, str, str]:
        now = datetime.now(UTC)
        await self.session.execute(delete(OAuthState).where(OAuthState.expires_at <= now))
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        self.session.add(
            OAuthState(
                state_hash=hash_secret(state),
                flow=flow,
                nonce=nonce,
                encrypted_code_verifier=encrypt_oauth_state(verifier, self.settings),
                user_id=user_id,
                auth_session_id=auth_session_id,
                expires_at=now + OAUTH_STATE_TTL,
            )
        )
        await self.session.commit()
        return state, nonce, verifier

    async def consume_oauth_state(
        self, *, state: str, state_cookie: str, flow: str
    ) -> OAuthStateContext:
        if not state or not state_cookie or not hmac.compare_digest(state, state_cookie):
            raise HTTPException(status_code=400, detail="Invalid OAuth state")
        record = await AuthRepository(self.session).get_state(hash_secret(state), flow)
        if record is None:
            raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")
        # Decrypt before delete; commit the one-time consumption before calling Google.
        try:
            verifier = decrypt_oauth_state(record.encrypted_code_verifier, self.settings)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid OAuth state") from exc
        context = OAuthStateContext(
            nonce=record.nonce,
            code_verifier=verifier,
            user_id=record.user_id,
            auth_session_id=record.auth_session_id,
        )
        await self.session.delete(record)
        await self.session.commit()
        return context

    async def create_or_get_google_user(self, identity: GoogleIdentity) -> User:
        users = UserRepository(self.session)
        existing = await users.get_by_google_subject(identity.subject)
        if existing:
            if not existing.is_active:
                raise HTTPException(status_code=403, detail="Account is inactive")
            return existing
        email_owner = await users.get_by_email(identity.email)
        if email_owner:
            # Do not auto-link identities because a verified email matches.
            raise AccountConflict("An account with this email already exists")
        user = User(
            email=identity.email, full_name=identity.full_name, avatar_url=identity.avatar_url
        )
        self.session.add(user)
        await self.session.flush()
        self.session.add(
            OAuthAccount(
                user_id=user.id,
                provider="google",
                provider_account_id=identity.subject,
            )
        )
        try:
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            # A concurrent first login may have won the unique-subject race.
            existing = await users.get_by_google_subject(identity.subject)
            if existing:
                return existing
            raise
        return user

    async def issue_session(self, user_id: uuid.UUID) -> tuple[AuthSession, str, str]:
        session_id = uuid.uuid4()
        refresh_token = generate_refresh_token(session_id)
        auth_session = AuthSession(
            id=session_id,
            user_id=user_id,
            refresh_token_hash=hash_secret(refresh_token),
            expires_at=datetime.now(UTC) + timedelta(days=self.settings.refresh_token_expire_days),
        )
        self.session.add(auth_session)
        await self.session.commit()
        access_token = create_access_token(user_id, session_id, self.settings)
        return auth_session, access_token, refresh_token

    async def rotate_refresh_token(self, token: str) -> tuple[AuthSession, str, str] | None:
        try:
            session_id = uuid.UUID(token.split(".", 1)[0])
        except (ValueError, IndexError):
            return None
        auth_session = await AuthRepository(self.session).get_session(session_id, lock=True)
        now = datetime.now(UTC)
        if (
            auth_session is None
            or auth_session.revoked_at is not None
            or _as_utc(auth_session.expires_at) <= now
            or not hmac.compare_digest(auth_session.refresh_token_hash, hash_secret(token))
        ):
            await self.session.rollback()
            return None
        user = await UserRepository(self.session).get(auth_session.user_id)
        if user is None or not user.is_active:
            auth_session.revoked_at = now
            await self.session.commit()
            return None
        new_refresh = generate_refresh_token(auth_session.id)
        auth_session.refresh_token_hash = hash_secret(new_refresh)
        auth_session.last_used_at = now
        auth_session.expires_at = now + timedelta(days=self.settings.refresh_token_expire_days)
        await self.session.commit()
        return (
            auth_session,
            create_access_token(user.id, auth_session.id, self.settings),
            new_refresh,
        )

    async def revoke_refresh_token(self, token: str | None) -> None:
        if not token:
            return
        try:
            session_id = uuid.UUID(token.split(".", 1)[0])
        except (ValueError, IndexError):
            return
        auth_session = await AuthRepository(self.session).get_session(session_id, lock=True)
        if auth_session and hmac.compare_digest(
            auth_session.refresh_token_hash, hash_secret(token)
        ):
            auth_session.revoked_at = datetime.now(UTC)
            await self.session.commit()


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
