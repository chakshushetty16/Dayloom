"""Drive grant encryption, refresh, connection lifecycle, and token revocation."""

import asyncio
import json

import requests
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    CredentialEncryptionError,
    decrypt_credentials,
    drive_encryption_key,
    encrypt_credentials,
)
from app.integrations.storage.google_drive import DriveAuthorizationError, GoogleDriveStorage
from app.models.drive_connection import DriveConnection
from app.repositories.drive_repository import DriveRepository


class DriveNotConnected(RuntimeError):
    """Raised when this user has no active Drive grant."""


class DriveService:
    def __init__(self, session: AsyncSession, settings: Settings):
        self.session = session
        self.settings = settings
        self.repository = DriveRepository(session)

    async def get_connection(self, user_id) -> DriveConnection | None:
        return await self.repository.get_for_user(user_id)

    async def get_credentials(self, user_id) -> tuple[DriveConnection, Credentials]:
        connection = await self.repository.get_for_user(user_id)
        if (
            connection is None
            or connection.connection_status != "connected"
            or not connection.encrypted_credentials
        ):
            raise DriveNotConnected("Google Drive is not connected")
        key = drive_encryption_key(self.settings)
        try:
            info = json.loads(decrypt_credentials(connection.encrypted_credentials, key))
            credentials = Credentials.from_authorized_user_info(info)
        except (CredentialEncryptionError, ValueError, TypeError) as exc:
            raise DriveAuthorizationError("Google Drive authorization needs to be renewed") from exc
        if not credentials.valid:
            try:
                await asyncio.to_thread(credentials.refresh, GoogleRequest())
            except RefreshError as exc:
                connection.connection_status = "reconnect_required"
                await self.session.commit()
                raise DriveAuthorizationError(
                    "Google Drive authorization needs to be renewed"
                ) from exc
            connection.encrypted_credentials = encrypt_credentials(credentials.to_json(), key)
            await self.session.commit()
        return connection, credentials

    async def storage_for_user(self, user_id) -> tuple[DriveConnection, GoogleDriveStorage]:
        connection, credentials = await self.get_credentials(user_id)
        return connection, GoogleDriveStorage(credentials, user_id)

    async def save_connection(
        self, user_id, credentials: Credentials, folders: dict[str, str]
    ) -> DriveConnection:
        if not credentials.refresh_token:
            raise DriveAuthorizationError("Google did not provide offline Drive access")
        connection = await self.repository.get_for_user(user_id)
        if connection is None:
            connection = DriveConnection(user_id=user_id)
            self.session.add(connection)
        connection.encrypted_credentials = encrypt_credentials(
            credentials.to_json(), drive_encryption_key(self.settings)
        )
        connection.drive_folder_id = folders.get("root")
        connection.folders = folders
        connection.connection_status = "connected"
        await self.session.commit()
        return connection

    async def disconnect(self, user_id) -> bool:
        connection = await self.repository.get_for_user(user_id)
        if connection is None or not connection.encrypted_credentials:
            return False
        key = drive_encryption_key(self.settings)
        try:
            info = json.loads(decrypt_credentials(connection.encrypted_credentials, key))
            refresh_token = info.get("refresh_token")
        except (CredentialEncryptionError, ValueError, TypeError) as exc:
            raise DriveAuthorizationError(
                "Google Drive authorization could not be revoked"
            ) from exc
        if refresh_token:
            await asyncio.to_thread(_revoke_google_token, refresh_token)
        connection.encrypted_credentials = None
        connection.connection_status = "disconnected"
        # Folder ids remain so Dayloom can explain that Drive files are left untouched.
        await self.session.commit()
        return True


def _revoke_google_token(token: str) -> None:
    try:
        response = requests.post(
            "https://oauth2.googleapis.com/revoke", data={"token": token}, timeout=10
        )
    except requests.RequestException as exc:
        raise DriveAuthorizationError("Google Drive access could not be revoked") from exc
    if response.status_code not in {200, 400}:
        raise DriveAuthorizationError("Google Drive access could not be revoked")
