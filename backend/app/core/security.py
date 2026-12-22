"""Cryptographic helpers for application sessions and external credentials."""

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr

from app.core.config import Settings


class CredentialEncryptionError(ValueError):
    """Raised when encrypted provider credentials cannot be safely handled."""


def encrypt_credentials(value: str, key: str) -> bytes:
    try:
        return Fernet(key.encode("ascii")).encrypt(value.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise CredentialEncryptionError("A valid Fernet encryption key is required") from exc


def decrypt_credentials(value: bytes, key: str) -> str:
    try:
        return Fernet(key.encode("ascii")).decrypt(value).decode("utf-8")
    except (ValueError, TypeError, InvalidToken, UnicodeDecodeError) as exc:
        raise CredentialEncryptionError("Credentials could not be decrypted") from exc


def _app_secret(settings: Settings) -> str:
    if settings.secret_key is None:
        raise CredentialEncryptionError("Application secret is not configured")
    secret = settings.secret_key.get_secret_value()
    if len(secret) < 32:
        raise CredentialEncryptionError("Application secret must contain at least 32 characters")
    return secret


def encrypt_oauth_state(value: str, settings: Settings) -> bytes:
    # Domain-separated key material; this is not used for Drive credential encryption.
    derived = hmac.new(
        _app_secret(settings).encode(), b"dayloom:oauth-state:v1", hashlib.sha256
    ).digest()
    key = base64.urlsafe_b64encode(derived).decode("ascii")
    return Fernet(key).encrypt(value.encode("utf-8"))


def decrypt_oauth_state(value: bytes, settings: Settings) -> str:
    derived = hmac.new(
        _app_secret(settings).encode(), b"dayloom:oauth-state:v1", hashlib.sha256
    ).digest()
    key = base64.urlsafe_b64encode(derived).decode("ascii")
    try:
        return Fernet(key).decrypt(value).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError) as exc:
        raise CredentialEncryptionError("OAuth state could not be decrypted") from exc


def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_refresh_token(session_id: uuid.UUID) -> str:
    return f"{session_id}.{secrets.token_urlsafe(48)}"


def create_access_token(user_id: uuid.UUID, session_id: uuid.UUID, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "typ": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(payload, _app_secret(settings), algorithm="HS256")


def decode_access_token(token: str, settings: Settings) -> dict:
    return jwt.decode(
        token,
        _app_secret(settings),
        algorithms=["HS256"],
        options={"require": ["sub", "sid", "typ", "iat", "exp", "jti"]},
    )


def drive_encryption_key(settings: Settings) -> str:
    key: SecretStr | None = (
        settings.google_token_encryption_key or settings.drive_credentials_encryption_key
    )
    if key is None:
        raise CredentialEncryptionError("Google Drive token encryption is not configured")
    return key.get_secret_value()
