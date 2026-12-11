"""Google sign-in and Dayloom session endpoints."""

import logging
import uuid
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import Settings, get_settings
from app.core.csrf import require_csrf
from app.core.rate_limit import limiter
from app.core.security import CredentialEncryptionError
from app.db.session import get_db_session
from app.integrations.google.oauth import (
    GOOGLE_AUTH_SCOPES,
    GoogleOAuthError,
    authorization_url,
    create_flow,
    exchange_code,
    google_sign_in_configured,
    has_google_identity_scopes,
    verify_identity,
)
from app.models.user import User
from app.schemas.user import UserRead
from app.services.auth_service import AccountConflict, AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)
STATE_COOKIE = "dayloom_oauth_state"
ACCESS_COOKIE = "dayloom_access"
REFRESH_COOKIE = "dayloom_refresh"
CSRF_COOKIE = "dayloom_csrf"


def _require_auth_config(settings: Settings) -> None:
    if not google_sign_in_configured(settings):
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    if settings.secret_key is None or len(settings.secret_key.get_secret_value()) < 32:
        raise HTTPException(status_code=503, detail="Application authentication is not configured")


def _secure_cookie(settings: Settings) -> bool:
    return settings.app_env == "production"


def _set_state_cookie(
    response: Response, state: str, callback_uri: str, settings: Settings
) -> None:
    callback_path = urlsplit(callback_uri).path or "/"
    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=600,
        httponly=True,
        secure=_secure_cookie(settings),
        samesite="lax",
        path=callback_path,
    )


def set_auth_cookies(response: Response, access: str, refresh: str, settings: Settings) -> str:
    csrf_token = uuid.uuid4().hex + uuid.uuid4().hex
    secure = _secure_cookie(settings)
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=secure,
        samesite="lax",
        path=settings.api_v1_prefix,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=True,
        secure=secure,
        samesite="lax",
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=False,
        secure=secure,
        samesite="strict",
        path=settings.api_v1_prefix,
    )
    return csrf_token


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    secure = _secure_cookie(settings)
    response.delete_cookie(
        ACCESS_COOKIE, path=settings.api_v1_prefix, secure=secure, httponly=True, samesite="lax"
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path=f"{settings.api_v1_prefix}/auth",
        secure=secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        CSRF_COOKIE, path=settings.api_v1_prefix, secure=secure, httponly=False, samesite="strict"
    )


@router.get("/google", summary="Start Google sign-in")
async def google_sign_in(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    _require_auth_config(settings)
    await limiter.check(request, "google-sign-in", settings.auth_rate_limit_per_minute)
    service = AuthService(session, settings)
    try:
        state, nonce, verifier = await service.create_oauth_state(flow="sign_in")
    except CredentialEncryptionError as exc:
        raise HTTPException(
            status_code=503, detail="Application authentication is not configured"
        ) from exc
    flow = create_flow(
        settings,
        redirect_uri=settings.google_redirect_uri,
        scopes=GOOGLE_AUTH_SCOPES,
        state=state,
        code_verifier=verifier,
    )
    response = RedirectResponse(authorization_url(flow, state=state, nonce=nonce), status_code=302)
    _set_state_cookie(response, state, settings.google_redirect_uri, settings)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/google/callback", summary="Complete Google sign-in")
async def google_callback(
    request: Request,
    state: str = Query(min_length=16, max_length=256),
    code: str | None = Query(default=None, max_length=4096),
    error: str | None = Query(default=None, max_length=128),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    _require_auth_config(settings)
    await limiter.check(request, "google-callback", settings.auth_rate_limit_per_minute)
    service = AuthService(session, settings)
    context = await service.consume_oauth_state(
        state=state, state_cookie=request.cookies.get(STATE_COOKIE, ""), flow="sign_in"
    )
    if error or not code:
        response = RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?auth_error=google_sign_in_failed"
        )
        response.delete_cookie(
            STATE_COOKIE, path=urlsplit(settings.google_redirect_uri).path or "/"
        )
        return response
    flow = create_flow(
        settings,
        redirect_uri=settings.google_redirect_uri,
        scopes=GOOGLE_AUTH_SCOPES,
        state=state,
        code_verifier=context.code_verifier,
    )
    try:
        credentials = await exchange_code(flow, code)
    except GoogleOAuthError as exc:
        raise HTTPException(
            status_code=401,
            detail=(
                "Google authorization code exchange failed; verify the matching client credentials "
                "and callback URI"
            ),
        ) from exc
    granted_scopes = credentials.granted_scopes or credentials.scopes or []
    if not has_google_identity_scopes(granted_scopes):
        logger.warning("Google token response did not grant the required identity scopes")
        raise HTTPException(
            status_code=401,
            detail="Google did not grant the required sign-in permissions",
        )
    if not credentials.id_token:
        logger.warning("Google token response did not include an ID token")
        raise HTTPException(status_code=401, detail="Google did not return an identity token")
    try:
        identity = await verify_identity(credentials.id_token, settings, context.nonce)
        user = await service.create_or_get_google_user(identity)
    except AccountConflict as exc:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists"
        ) from exc
    except GoogleOAuthError as exc:
        raise HTTPException(
            status_code=401,
            detail=(
                "Google identity token verification failed; restart sign-in and check the Google "
                "client ID"
            ),
        ) from exc
    _, access, refresh = await service.issue_session(user.id)
    response = RedirectResponse(f"{settings.frontend_url.rstrip('/')}/", status_code=303)
    set_auth_cookies(response, access, refresh, settings)
    response.delete_cookie(STATE_COOKIE, path=urlsplit(settings.google_redirect_uri).path or "/")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.post("/refresh", dependencies=[Depends(require_csrf)], summary="Rotate refresh token")
async def refresh_session(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await limiter.check(request, "session-refresh", settings.auth_rate_limit_per_minute)
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Refresh session is unavailable")
    rotated = await AuthService(session, settings).rotate_refresh_token(token)
    if rotated is None:
        response = Response(status_code=401)
        clear_auth_cookies(response, settings)
        return response
    _, access, refresh = rotated
    response = Response(status_code=204)
    set_auth_cookies(response, access, refresh, settings)
    return response


@router.post("/logout", status_code=204, dependencies=[Depends(require_csrf)])
async def logout(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
):
    await AuthService(session, settings).revoke_refresh_token(request.cookies.get(REFRESH_COOKIE))
    response = Response(status_code=204)
    clear_auth_cookies(response, settings)
    return response


@router.get("/me", response_model=UserRead)
async def current_user(user: User = Depends(get_current_user)) -> User:
    return user
