"""Owner-scoped media operations and Drive upload reconciliation."""

import hashlib
import logging
import uuid
from typing import BinaryIO, Protocol

from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.integrations.storage.google_drive import (
    DriveAuthorizationError,
    DriveOperationError,
    GoogleDriveStorage,
)
from app.models.media import MediaAsset, MediaMetadata
from app.repositories.media_repository import MediaRepository
from app.services.drive_service import DriveNotConnected, DriveService
from app.utils.file_validation import ValidatedUpload, validate_upload
from app.utils.media_metadata import extract_media_metadata

logger = logging.getLogger(__name__)


class ProcessingDispatcher(Protocol):
    async def dispatch(self, *, user_id: uuid.UUID, media_id: uuid.UUID) -> None: ...


class ProcessingUnavailable(RuntimeError):
    """No real media-processing worker is configured in this phase."""


class MediaService:
    def __init__(self, session: AsyncSession, settings: Settings):
        self.session = session
        self.settings = settings
        self.media = MediaRepository(session)
        self.drive = DriveService(session, settings)

    async def upload(
        self, *, user_id: uuid.UUID, file: UploadFile, idempotency_key: str | None
    ) -> MediaAsset:
        validated = await validate_upload(file, self.settings)
        digest = await _sha256_upload(file)
        connection, storage = await self._storage(user_id)
        folder_id = connection.folders.get(validated.category)
        if not folder_id:
            folders = await storage.ensure_folder_hierarchy(connection.folders)
            connection.folders = folders
            connection.drive_folder_id = folders["root"]
            await self.session.commit()
            folder_id = folders[validated.category]

        if idempotency_key:
            existing = await self.media.get_by_idempotency_key(user_id, idempotency_key)
            if existing:
                if existing.content_sha256 != digest:
                    raise HTTPException(
                        status_code=409, detail="Idempotency key was already used for another file"
                    )
                if existing.processing_status == "uploaded":
                    return existing
                reconciled = await storage.find_media_file(existing.id)
                if reconciled:
                    return await self._finish_upload(
                        existing,
                        reconciled,
                        validated,
                        file.file,
                        user_id,
                    )
                existing.processing_status = "processing"
                existing.original_filename = validated.filename
                existing.mime_type = validated.mime_type
                existing.category = validated.category
                existing.file_size = validated.file_size
                existing.content_sha256 = digest
                await self.session.commit()
                asset = existing
            else:
                asset = await self._create_pending(user_id, validated, idempotency_key, digest)
        else:
            asset = await self._create_pending(user_id, validated, None, digest)

        try:
            remote = await storage.upload_file(
                file.file,
                filename=validated.filename,
                mime_type=validated.mime_type,
                file_size=validated.file_size,
                parent_id=folder_id,
                media_id=asset.id,
            )
        except DriveAuthorizationError as exc:
            await self._mark_failed(asset.id, user_id)
            raise HTTPException(
                status_code=409, detail="Reconnect Google Drive before uploading"
            ) from exc
        except DriveOperationError as exc:
            await self._mark_failed(asset.id, user_id)
            raise HTTPException(status_code=502, detail="Google Drive upload failed") from exc

        return await self._finish_upload(asset, remote, validated, file.file, user_id, storage)

    async def _storage(self, user_id: uuid.UUID) -> tuple[object, GoogleDriveStorage]:
        try:
            return await self.drive.storage_for_user(user_id)
        except DriveNotConnected as exc:
            raise HTTPException(
                status_code=409, detail="Connect Google Drive before uploading"
            ) from exc
        except DriveAuthorizationError as exc:
            raise HTTPException(
                status_code=409, detail="Reconnect Google Drive before uploading"
            ) from exc

    async def _create_pending(
        self,
        user_id: uuid.UUID,
        upload: ValidatedUpload,
        idempotency_key: str | None,
        digest: str,
    ) -> MediaAsset:
        asset_id = uuid.uuid4()
        asset = MediaAsset(
            id=asset_id,
            user_id=user_id,
            original_filename=upload.filename,
            mime_type=upload.mime_type,
            category=upload.category,
            file_size=upload.file_size,
            storage_provider="google_drive",
            storage_file_id=f"pending:{asset_id}",
            processing_status="processing",
            idempotency_key=idempotency_key,
            content_sha256=digest,
        )
        self.session.add(asset)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if idempotency_key:
                existing = await self.media.get_by_idempotency_key(user_id, idempotency_key)
                if existing and existing.content_sha256 == digest:
                    raise HTTPException(
                        status_code=409,
                        detail=(
                            "An upload with this idempotency key is already in progress; retry it"
                        ),
                    ) from exc
            raise HTTPException(status_code=409, detail="Upload could not be registered") from exc
        return asset

    async def _finish_upload(
        self,
        asset: MediaAsset,
        remote: dict,
        upload: ValidatedUpload,
        stream: BinaryIO,
        user_id: uuid.UUID,
        storage: GoogleDriveStorage | None = None,
    ) -> MediaAsset:
        captured_at, extracted = extract_media_metadata(stream, upload.category)
        asset.storage_file_id = remote["id"]
        asset.original_filename = upload.filename
        asset.mime_type = upload.mime_type
        asset.category = upload.category
        asset.file_size = upload.file_size
        asset.captured_at = captured_at
        asset.processing_status = "uploaded"
        asset.metadata_record = MediaMetadata(
            metadata_json={
                **extracted,
                "drive_created_time": remote.get("createdTime"),
                "drive_modified_time": remote.get("modifiedTime"),
            }
        )
        try:
            await self.session.commit()
        except Exception as exc:
            media_id = asset.id
            await self.session.rollback()
            if storage is not None:
                try:
                    await storage.delete_file(remote["id"])
                except DriveOperationError:
                    # The persisted row and Drive marker allow retry reconciliation.
                    logger.warning("Drive upload compensation failed for media %s", media_id)
            raise HTTPException(
                status_code=503, detail="Upload could not be finalized; retry safely"
            ) from exc
        return asset

    async def _mark_failed(self, media_id: uuid.UUID, user_id: uuid.UUID) -> None:
        asset = await self.media.get_owned(media_id, user_id)
        if asset:
            asset.processing_status = "failed"
            await self.session.commit()

    async def list_media(self, user_id: uuid.UUID, **filters):
        page = filters.pop("page")
        page_size = filters.pop("page_size")
        rows, total = await self.media.list_owned(
            user_id,
            offset=(page - 1) * page_size,
            limit=page_size,
            **filters,
        )
        return rows, total

    async def get_owned(self, user_id: uuid.UUID, media_id: uuid.UUID) -> MediaAsset:
        asset = await self.media.get_owned(media_id, user_id)
        if asset is None:
            raise HTTPException(status_code=404, detail="Media not found")
        return asset

    async def get_preview(self, user_id: uuid.UUID, media_id: uuid.UUID):
        asset = await self.get_owned(user_id, media_id)
        _, storage = await self._storage(user_id)
        if asset.storage_file_id.startswith("pending:"):
            raise HTTPException(status_code=409, detail="Media upload is not ready")
        try:
            return await storage.get_file(asset.storage_file_id)
        except DriveAuthorizationError as exc:
            raise HTTPException(
                status_code=409, detail="Reconnect Google Drive to access media"
            ) from exc
        except DriveOperationError as exc:
            raise HTTPException(status_code=502, detail="Media preview is unavailable") from exc

    async def delete(self, user_id: uuid.UUID, media_id: uuid.UUID) -> None:
        asset = await self.get_owned(user_id, media_id)
        _, storage = await self._storage(user_id)
        if not asset.storage_file_id.startswith("pending:"):
            try:
                await storage.delete_file(asset.storage_file_id)
            except DriveAuthorizationError as exc:
                raise HTTPException(
                    status_code=409, detail="Reconnect Google Drive before deleting media"
                ) from exc
            except DriveOperationError as exc:
                raise HTTPException(
                    status_code=502, detail="Google Drive file could not be deleted"
                ) from exc
        await self.session.delete(asset)
        await self.session.commit()

    async def retry(
        self, user_id: uuid.UUID, media_id: uuid.UUID, dispatcher: ProcessingDispatcher
    ) -> None:
        asset = await self.get_owned(user_id, media_id)
        if asset.processing_status != "failed":
            raise HTTPException(status_code=409, detail="Only failed media can be retried")
        if asset.storage_file_id.startswith("pending:"):
            raise HTTPException(
                status_code=409, detail="Re-upload this file using the same Idempotency-Key"
            )
        try:
            await dispatcher.dispatch(user_id=user_id, media_id=media_id)
        except ProcessingUnavailable as exc:
            raise HTTPException(
                status_code=503, detail="Media processing is not configured"
            ) from exc


async def _sha256_upload(file: UploadFile) -> str:
    digest = hashlib.sha256()
    await file.seek(0)
    while chunk := await file.read(1024 * 1024):
        digest.update(chunk)
    await file.seek(0)
    return digest.hexdigest()
