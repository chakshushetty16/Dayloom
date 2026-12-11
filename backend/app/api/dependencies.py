"""Reusable authentication and request authorization dependencies."""

import uuid
from datetime import UTC, datetime

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import CredentialEncryptionError, decode_access_token
from app.db.session import get_db_session
from app.models.user import User
from app.repositories.auth_repository import AuthRepository
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> User:
    token = credentials.credentials if credentials else request.cookies.get("dayloom_access")
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(token, settings)
        if claims.get("typ") != "access":
            raise ValueError("Wrong token type")
        user_id = uuid.UUID(claims["sub"])
        session_id = uuid.UUID(claims["sid"])
    except CredentialEncryptionError as exc:
        raise HTTPException(status_code=503, detail="Authentication is not configured") from exc
    except (jwt.PyJWTError, KeyError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    auth_session = await AuthRepository(session).get_session(session_id)
    expires_at = auth_session.expires_at if auth_session else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if (
        auth_session is None
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or expires_at <= datetime.now(UTC)
    ):
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = await UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account is unavailable")
    request.state.auth_session_id = session_id
    return user
