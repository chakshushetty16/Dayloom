"""Authenticated, separate Google Drive consent and connection lifecycle."""

from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.api.v1.endpoints.auth import STATE_COOKIE, _secure_cookie, _set_state_cookie
from app.core.config import Settings, get_settings
from app.core.csrf import require_csrf
from app.core.rate_limit import limiter
from app.core.security import CredentialEncryptionError, drive_encryption_key
from app.db.session import get_db_session
from app.integrations.google.oauth import (
    GoogleIntegrationNotConfigured,
    GoogleOAuthError,
    authorization_url,
    create_flow,
    exchange_code,
    google_drive_configured,
)
from app.integrations.storage.google_drive import DriveOperationError, GoogleDriveStorage
from app.models.user import User
from app.repositories.auth_repository import AuthRepository
from app.services.auth_service import AuthService
from app.services.drive_service import DriveAuthorizationError, DriveService

router = APIRouter(prefix="/integrations/google/drive", tags=["google-drive"])
DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"


def _redirect_uri(settings: Settings) -> str:
    return settings.google_drive_redirect_uri or (
        f"{settings.backend_url.rstrip('/')}{settings.api_v1_prefix}/integrations/google/drive/callback"
    )


def _require_drive_config(settings: Settings) -> str:
    if not google_drive_configured(settings):
        raise HTTPException(status_code=503, detail="Google Drive is not configured")
    if settings.secret_key is None or len(settings.secret_key.get_secret_value()) < 32:
        raise HTTPException(status_code=503, detail="Application authentication is not configured")
    try:
        drive_encryption_key(settings)
    except CredentialEncryptionError as exc:
        raise HTTPException(
            status_code=503, detail="Google Drive encryption is not configured"
        ) from exc
    scopes = [item.strip() for item in settings.google_drive_scopes.split(",") if item.strip()]
    if scopes != [DRIVE_FILE_SCOPE]:
        raise HTTPException(status_code=503, detail="Configure only the Google Drive file scope")
    return _redirect_uri(settings)


@router.get("/status")
async def drive_status(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    connection = await DriveService(session, settings).get_connection(user.id)
    return {
        "connected": bool(connection and connection.connection_status == "connected"),
        "status": connection.connection_status if connection else "disconnected",
        "connected_at": connection.created_at if connection else None,
    }


@router.get("/connect", summary="Start separate Google Drive consent")
async def connect_drive(
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    redirect_uri = _require_drive_config(settings)
    await limiter.check(request, "drive-connect", settings.auth_rate_limit_per_minute)
    auth_session_id = getattr(request.state, "auth_session_id", None)
    if auth_session_id is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    service = AuthService(session, settings)
    state, nonce, verifier = await service.create_oauth_state(
        flow="drive", user_id=user.id, auth_session_id=auth_session_id
    )
    flow = create_flow(
        settings,
        redirect_uri=redirect_uri,
        scopes=[DRIVE_FILE_SCOPE],
        state=state,
        code_verifier=verifier,
    )
    response = RedirectResponse(
        authorization_url(flow, state=state, nonce=nonce, prompt="consent"), status_code=302
    )
    _set_state_cookie(response, state, redirect_uri, settings)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/callback", summary="Complete Google Drive consent")
async def drive_callback(
    request: Request,
    state: str = Query(min_length=16, max_length=256),
    code: str | None = Query(default=None, max_length=4096),
    error: str | None = Query(default=None, max_length=128),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    redirect_uri = _require_drive_config(settings)
    context = await AuthService(session, settings).consume_oauth_state(
        state=state, state_cookie=request.cookies.get(STATE_COOKIE, ""), flow="drive"
    )
    if error or not code:
        response = RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?drive_error=authorization_failed"
        )
        response.delete_cookie(STATE_COOKIE, path=urlsplit(redirect_uri).path or "/")
        return response
    if context.user_id is None or context.auth_session_id is None:
        raise HTTPException(status_code=400, detail="Invalid Drive authorization state")
    auth_session = await AuthRepository(session).get_session(context.auth_session_id)
    if (
        auth_session is None
        or auth_session.user_id != context.user_id
        or auth_session.revoked_at is not None
        or _utc(auth_session.expires_at) <= datetime.now(UTC)
    ):
        raise HTTPException(
            status_code=401, detail="The initiating Dayloom session is no longer active"
        )
    flow = create_flow(
        settings,
        redirect_uri=redirect_uri,
        scopes=[DRIVE_FILE_SCOPE],
        state=state,
        code_verifier=context.code_verifier,
    )
    try:
        credentials = await exchange_code(flow, code)
        granted_scopes = credentials.granted_scopes or credentials.scopes or []
        if DRIVE_FILE_SCOPE not in granted_scopes:
            raise DriveAuthorizationError("Google Drive file permission was not granted")
        existing = await DriveService(session, settings).get_connection(context.user_id)
        storage = GoogleDriveStorage(credentials, context.user_id)
        folders = await storage.ensure_folder_hierarchy(existing.folders if existing else None)
        await DriveService(session, settings).save_connection(context.user_id, credentials, folders)
    except GoogleOAuthError as exc:
        raise HTTPException(
            status_code=401, detail="Google Drive authorization could not be completed"
        ) from exc
    except (DriveAuthorizationError, DriveOperationError) as exc:
        raise HTTPException(status_code=502, detail="Google Drive could not be connected") from exc
    except GoogleIntegrationNotConfigured as exc:
        raise HTTPException(status_code=503, detail="Google Drive is not configured") from exc
    response = RedirectResponse(
        f"{settings.frontend_url.rstrip('/')}/?drive=connected", status_code=303
    )
    response.delete_cookie(
        STATE_COOKIE,
        path=urlsplit(redirect_uri).path or "/",
        secure=_secure_cookie(settings),
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.post("/disconnect", dependencies=[Depends(require_csrf)])
async def disconnect_drive(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    try:
        await DriveService(session, settings).disconnect(user.id)
    except DriveAuthorizationError as exc:
        raise HTTPException(
            status_code=502, detail="Google Drive could not be disconnected safely"
        ) from exc
    return {"connected": False, "files_deleted": False}


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
