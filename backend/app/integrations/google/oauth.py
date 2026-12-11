"""Google authorization-code and verified ID-token integration."""

import asyncio
import logging
import os
import traceback
from dataclasses import dataclass

from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow
from requests_oauthlib import OAuth2Session

from app.core.config import Settings

# Google expands the `email` and `profile` aliases in its token response. OAuthlib
# otherwise rejects that equivalent grant before the application can validate it.
# Both OAuth callbacks check their granted scopes explicitly after this check is relaxed.
if not os.environ.get("OAUTHLIB_RELAX_TOKEN_SCOPE"):
    os.environ["OAUTHLIB_RELAX_TOKEN_SCOPE"] = "1"

GOOGLE_AUTH_SCOPES = ["openid", "email", "profile"]
GOOGLE_EMAIL_SCOPES = {"email", "https://www.googleapis.com/auth/userinfo.email"}
GOOGLE_PROFILE_SCOPES = {"profile", "https://www.googleapis.com/auth/userinfo.profile"}
GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"
logger = logging.getLogger(__name__)


class GoogleIntegrationNotConfigured(RuntimeError):
    """Raised only when a Google-backed feature is requested without config."""


class GoogleOAuthError(RuntimeError):
    """Raised when a Google authorization exchange fails safely."""


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    full_name: str | None
    avatar_url: str | None


def has_google_identity_scopes(scopes: list[str] | None) -> bool:
    """Require the OpenID, email, and profile grants, accepting Google's aliases."""
    granted = set(scopes or [])
    return (
        "openid" in granted
        and bool(granted & GOOGLE_EMAIL_SCOPES)
        and bool(granted & GOOGLE_PROFILE_SCOPES)
    )


def google_sign_in_configured(settings: Settings) -> bool:
    return bool(
        settings.google_client_id and settings.google_client_secret and settings.google_redirect_uri
    )


def google_drive_configured(settings: Settings) -> bool:
    return bool(
        settings.google_client_id
        and settings.google_client_secret
        and (settings.google_drive_redirect_uri or settings.backend_url)
    )


def _client_config(settings: Settings) -> dict:
    if not settings.google_client_id or not settings.google_client_secret:
        raise GoogleIntegrationNotConfigured("Google OAuth is not configured")
    return {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret.get_secret_value(),
            "auth_uri": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_uri": GOOGLE_TOKEN_URI,
        }
    }


def create_flow(
    settings: Settings,
    *,
    redirect_uri: str,
    scopes: list[str],
    state: str,
    code_verifier: str,
) -> Flow:
    config = _client_config(settings)
    oauth_session = OAuth2Session(
        client_id=config["web"]["client_id"],
        redirect_uri=redirect_uri,
        scope=scopes,
        state=state,
    )
    return Flow(
        oauth_session,
        "web",
        config,
        redirect_uri=redirect_uri,
        code_verifier=code_verifier,
        autogenerate_code_verifier=False,
    )


def authorization_url(flow: Flow, *, state: str, nonce: str, prompt: str = "select_account") -> str:
    url, _ = flow.authorization_url(
        state=state,
        nonce=nonce,
        access_type="offline",
        include_granted_scopes="true",
        prompt=prompt,
    )
    return url


async def exchange_code(flow: Flow, code: str):
    try:
        await asyncio.to_thread(flow.fetch_token, code=code)
        return flow.credentials
    except Exception as exc:
        frames = traceback.extract_tb(exc.__traceback__)
        origin = frames[-1] if frames else None
        if origin:
            logger.warning(
                "Google authorization code exchange failed (%s at %s:%s)",
                type(exc).__name__,
                origin.name,
                origin.lineno,
            )
        else:
            logger.warning("Google authorization code exchange failed (%s)", type(exc).__name__)
        raise GoogleOAuthError("Google authorization could not be completed") from exc


async def verify_identity(
    id_token_value: str, settings: Settings, expected_nonce: str
) -> GoogleIdentity:
    if not settings.google_client_id:
        raise GoogleIntegrationNotConfigured("Google sign-in is not configured")
    try:
        claims = await asyncio.to_thread(
            id_token.verify_oauth2_token,
            id_token_value,
            GoogleRequest(),
            settings.google_client_id,
        )
    except Exception as exc:
        logger.warning("Google ID token cryptographic verification failed (%s)", type(exc).__name__)
        raise GoogleOAuthError("Google identity token is invalid") from exc
    if claims.get("nonce") != expected_nonce:
        logger.warning("Google ID token rejected: nonce mismatch")
        raise GoogleOAuthError("Google identity token is invalid")
    if claims.get("email_verified") is not True:
        logger.warning("Google ID token rejected: email is not verified")
        raise GoogleOAuthError("Google identity token is invalid")
    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject or not isinstance(email, str) or not email:
        raise GoogleOAuthError("Google identity token is invalid")
    return GoogleIdentity(
        subject=subject,
        email=email.lower(),
        full_name=claims.get("name") if isinstance(claims.get("name"), str) else None,
        avatar_url=claims.get("picture") if isinstance(claims.get("picture"), str) else None,
    )
