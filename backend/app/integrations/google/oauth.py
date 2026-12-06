"""Google OAuth configuration checks; no authorization flow is active yet."""

from app.core.config import Settings


def google_sign_in_configured(settings: Settings) -> bool:
    return bool(
        settings.google_client_id and settings.google_client_secret and settings.google_redirect_uri
    )
