"""Database-backed Phase 2 service tests with isolated in-memory SQLite."""

import tempfile
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException, UploadFile
from google.oauth2.credentials import Credentials
from PIL import Image
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decrypt_credentials, drive_encryption_key
from app.integrations.google.oauth import GoogleIdentity
from app.integrations.storage.google_drive import DriveOperationError, GoogleDriveStorage
from app.models.auth_session import AuthSession
from app.models.drive_connection import DriveConnection
from app.models.media import MediaAsset
from app.models.user import User
from app.services.auth_service import AccountConflict, AuthService
from app.services.drive_service import DriveService
from app.services.media_service import MediaService


async def _user(session, email="user@example.com"):
    user = User(email=email, is_active=True)
    session.add(user)
    await session.commit()
    return user


async def _image_upload(filename="memory.png"):
    stream = tempfile.SpooledTemporaryFile()
    Image.new("RGB", (2, 3), color="blue").save(stream, format="PNG")
    stream.seek(0)
    return UploadFile(filename=filename, file=stream, headers={"content-type": "image/png"})


class FakeDriveStorage:
    def __init__(self):
        self.uploads = []
        self.deleted = []
        self.delete_attempts = []
        self.fail_upload = False
        self.fail_delete = False

    async def ensure_folder_hierarchy(self, folders=None):
        return {"root": "root-id", "photo": "photo-id", "video": "video-id", "audio": "audio-id"}

    async def find_media_file(self, media_id):
        return None

    async def upload_file(self, stream, **kwargs):
        if self.fail_upload:
            raise DriveOperationError("simulated Drive failure")
        self.uploads.append(kwargs)
        return {"id": f"drive-{kwargs['media_id']}", "createdTime": "2026-01-02T03:04:05Z"}

    async def delete_file(self, file_id):
        self.delete_attempts.append(file_id)
        if self.fail_delete:
            raise DriveOperationError("simulated Drive delete failure")
        self.deleted.append(file_id)


def _credentials():
    return Credentials(
        token="access-token",
        refresh_token="refresh-secret",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/drive.file"],
        expiry=datetime.now(UTC) + timedelta(hours=1),
    )


async def test_oauth_state_is_bound_and_consumed_once(test_database, test_settings):
    async with test_database() as session:
        user = await _user(session)
        auth_session = AuthSession(
            user_id=user.id,
            refresh_token_hash="b" * 64,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
        session.add(auth_session)
        await session.commit()
        service = AuthService(session, test_settings)
        state, nonce, verifier = await service.create_oauth_state(
            flow="drive", user_id=user.id, auth_session_id=auth_session.id
        )

        with pytest.raises(HTTPException) as error:
            await service.consume_oauth_state(state=state, state_cookie="wrong", flow="drive")
        assert error.value.status_code == 400

        context = await service.consume_oauth_state(state=state, state_cookie=state, flow="drive")
        assert (context.nonce, context.code_verifier, context.user_id) == (nonce, verifier, user.id)
        with pytest.raises(HTTPException):
            await service.consume_oauth_state(state=state, state_cookie=state, flow="drive")


async def test_google_user_creation_lookup_and_no_email_only_linking(test_database, test_settings):
    identity = GoogleIdentity("google-sub", "user@example.com", "User", None)
    async with test_database() as session:
        service = AuthService(session, test_settings)
        created = await service.create_or_get_google_user(identity)
        returned = await service.create_or_get_google_user(identity)
        assert returned.id == created.id

        with pytest.raises(AccountConflict):
            await service.create_or_get_google_user(
                GoogleIdentity("different-sub", identity.email, "User", None)
            )


async def test_refresh_rotation_and_logout_revoke_session(test_database, test_settings):
    async with test_database() as session:
        user = await _user(session)
        service = AuthService(session, test_settings)
        auth_session, _, original = await service.issue_session(user.id)

        rotated = await service.rotate_refresh_token(original)
        assert rotated is not None
        assert rotated[0].id == auth_session.id
        assert await service.rotate_refresh_token(original) is None

        current_token = rotated[2]
        await service.revoke_refresh_token(current_token)
        row = await session.get(AuthSession, auth_session.id)
        assert row is not None and row.revoked_at is not None


async def test_drive_tokens_are_encrypted_and_disconnect_preserves_files(
    monkeypatch, test_database, test_settings
):
    revoked = []
    monkeypatch.setattr("app.services.drive_service._revoke_google_token", revoked.append)
    async with test_database() as session:
        user = await _user(session)
        drive = DriveService(session, test_settings)
        connection = await drive.save_connection(
            user.id,
            _credentials(),
            {"root": "root-id", "photo": "photo-id"},
        )
        assert b"refresh-secret" not in connection.encrypted_credentials
        assert connection.connection_status == "connected"
        assert (await drive.get_credentials(user.id))[1].refresh_token == "refresh-secret"

        asset = MediaAsset(
            user_id=user.id,
            original_filename="memory.png",
            mime_type="image/png",
            category="photo",
            file_size=20,
            storage_provider="google_drive",
            storage_file_id="drive-file-id",
        )
        session.add(asset)
        await session.commit()

        assert await drive.disconnect(user.id)
        await session.refresh(connection)
        assert connection.encrypted_credentials is None
        assert connection.connection_status == "disconnected"
        assert revoked == ["refresh-secret"]
        assert await session.get(MediaAsset, asset.id) is not None


async def test_drive_expired_credentials_refresh_and_persist(
    monkeypatch, test_database, test_settings
):
    async with test_database() as session:
        user = await _user(session)
        expired = Credentials(
            token="old-access",
            refresh_token="refresh-secret",
            token_uri="https://oauth2.googleapis.com/token",
            client_id="test-client-id",
            client_secret="test-client-secret",
            scopes=["https://www.googleapis.com/auth/drive.file"],
            expiry=datetime.now(UTC) - timedelta(minutes=2),
        )
        drive = DriveService(session, test_settings)
        connection = await drive.save_connection(user.id, expired, {"root": "r"})

        def refresh(credentials, _request):
            credentials.token = "new-access"
            credentials.expiry = datetime.now(UTC) + timedelta(hours=1)

        async def run_inline(function, *args):
            return function(*args)

        monkeypatch.setattr("app.services.drive_service.Credentials.refresh", refresh)
        monkeypatch.setattr("app.services.drive_service.asyncio.to_thread", run_inline)
        _, refreshed = await drive.get_credentials(user.id)
        assert refreshed.token == "new-access"
        await session.refresh(connection)
        decrypted = decrypt_credentials(
            connection.encrypted_credentials, drive_encryption_key(test_settings)
        )
        assert '"token": "new-access"' in decrypted


async def test_media_upload_idempotency_metadata_and_pagination(
    monkeypatch, test_database, test_settings
):
    fake_storage = FakeDriveStorage()

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={"photo": "photo-id"}), fake_storage

    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    async with test_database() as session:
        user = await _user(session)
        service = MediaService(session, test_settings)
        uploaded = await service.upload(
            user_id=user.id, file=await _image_upload(), idempotency_key="image-upload-0001"
        )
        repeated = await service.upload(
            user_id=user.id, file=await _image_upload(), idempotency_key="image-upload-0001"
        )
        second = await service.upload(
            user_id=user.id,
            file=await _image_upload("another.png"),
            idempotency_key="image-upload-0003",
        )
        rows, total = await service.list_media(user.id, page=1, page_size=10)

        assert repeated.id == uploaded.id
        assert len(fake_storage.uploads) == 2
        assert uploaded.processing_status == "uploaded"
        assert uploaded.category == "photo"
        assert uploaded.metadata_record.metadata_json["width"] == 2
        assert second.id != uploaded.id
        assert (len(rows), total) == (2, 2)


async def test_video_upload_uses_video_category(monkeypatch, test_database, test_settings):
    fake_storage = FakeDriveStorage()

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={"video": "video-id"}), fake_storage

    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    stream = tempfile.SpooledTemporaryFile()
    stream.write(b"\x00\x00\x00\x18ftypisom" + b"x" * 8)
    stream.seek(0)
    upload = UploadFile(filename="clip.mp4", file=stream, headers={"content-type": "video/mp4"})
    async with test_database() as session:
        user = await _user(session)
        asset = await MediaService(session, test_settings).upload(
            user_id=user.id, file=upload, idempotency_key="video-upload-0001"
        )
        assert asset.category == "video"
        assert asset.mime_type == "video/mp4"


async def test_drive_upload_failure_is_recorded_for_retry(
    monkeypatch, test_database, test_settings
):
    fake_storage = FakeDriveStorage()
    fake_storage.fail_upload = True

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={"photo": "photo-id"}), fake_storage

    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    async with test_database() as session:
        user = await _user(session)
        with pytest.raises(HTTPException) as error:
            await MediaService(session, test_settings).upload(
                user_id=user.id, file=await _image_upload(), idempotency_key="image-upload-0002"
            )
        assert error.value.status_code == 502
        row = await session.scalar(select(MediaAsset).where(MediaAsset.user_id == user.id))
        assert row is not None and row.processing_status == "failed"


async def test_database_finalize_failure_compensates_drive_upload(
    monkeypatch, test_database, test_settings
):
    fake_storage = FakeDriveStorage()
    fake_storage.fail_delete = True
    original_commit = AsyncSession.commit
    commit_count = 0

    async def fail_finalize(self):
        nonlocal commit_count
        commit_count += 1
        if commit_count == 3:
            raise SQLAlchemyError("simulated database finalize failure")
        await original_commit(self)

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={"photo": "photo-id"}), fake_storage

    monkeypatch.setattr(AsyncSession, "commit", fail_finalize)
    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    async with test_database() as session:
        user = await _user(session)
        user_id = user.id
        with pytest.raises(HTTPException) as error:
            await MediaService(session, test_settings).upload(
                user_id=user.id, file=await _image_upload(), idempotency_key="image-upload-0004"
            )
        assert error.value.status_code == 503
        assert fake_storage.delete_attempts[0].startswith("drive-")
        assert not fake_storage.deleted
        row = await session.scalar(select(MediaAsset).where(MediaAsset.user_id == user_id))
        assert row is not None and row.storage_file_id.startswith("pending:")


async def test_media_validation_size_and_owner_enforcement(test_database, test_settings):
    async with test_database() as session:
        owner, stranger = await _user(session), await _user(session, "other@example.com")
        asset = MediaAsset(
            user_id=owner.id,
            original_filename="memory.png",
            mime_type="image/png",
            category="photo",
            file_size=20,
            storage_provider="google_drive",
            storage_file_id="drive-file-id",
        )
        session.add(asset)
        await session.commit()
        service = MediaService(session, test_settings)

        with pytest.raises(HTTPException) as error:
            await service.get_owned(stranger.id, asset.id)
        assert error.value.status_code == 404

        with pytest.raises(HTTPException) as error:
            await service.upload(
                user_id=owner.id,
                file=UploadFile(filename="image.exe", file=tempfile.SpooledTemporaryFile()),
                idempotency_key=None,
            )
        assert error.value.status_code == 415


async def test_media_delete_removes_remote_file_before_database_row(
    monkeypatch, test_database, test_settings
):
    fake_storage = FakeDriveStorage()

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={}), fake_storage

    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    async with test_database() as session:
        user = await _user(session)
        asset = MediaAsset(
            user_id=user.id,
            original_filename="memory.png",
            mime_type="image/png",
            category="photo",
            file_size=20,
            storage_provider="google_drive",
            storage_file_id="drive-file-id",
        )
        session.add(asset)
        await session.commit()
        media_id = asset.id

        await MediaService(session, test_settings).delete(user.id, media_id)

        assert fake_storage.deleted == ["drive-file-id"]
        assert await session.get(MediaAsset, media_id) is None


async def test_failed_remote_delete_keeps_database_record(
    monkeypatch, test_database, test_settings
):
    fake_storage = FakeDriveStorage()
    fake_storage.fail_delete = True

    async def storage_for_user(self, user_id):
        return DriveConnection(user_id=user_id, folders={}), fake_storage

    monkeypatch.setattr(DriveService, "storage_for_user", storage_for_user)
    async with test_database() as session:
        user = await _user(session)
        asset = MediaAsset(
            user_id=user.id,
            original_filename="memory.png",
            mime_type="image/png",
            category="photo",
            file_size=20,
            storage_provider="google_drive",
            storage_file_id="drive-file-id",
        )
        session.add(asset)
        await session.commit()
        media_id = asset.id

        with pytest.raises(HTTPException) as error:
            await MediaService(session, test_settings).delete(user.id, media_id)

        assert error.value.status_code == 502
        assert await session.get(MediaAsset, media_id) is not None


async def test_protected_endpoint_requires_auth_and_hides_other_users_media(
    client, test_settings, test_database
):
    unauthorized = await client.get("/api/v1/auth/me")
    assert unauthorized.status_code == 401
    unauthorized_preview = await client.get(f"/api/v1/media/{uuid.uuid4()}/preview")
    assert unauthorized_preview.status_code == 401

    async with test_database() as session:
        owner, stranger = await _user(session), await _user(session, "other@example.com")
        asset = MediaAsset(
            user_id=owner.id,
            original_filename="private.png",
            mime_type="image/png",
            category="photo",
            file_size=20,
            storage_provider="google_drive",
            storage_file_id="private-drive-id",
        )
        auth_session = AuthSession(
            user_id=stranger.id,
            refresh_token_hash="a" * 64,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
        session.add_all([asset, auth_session])
        await session.commit()
        token = create_access_token(stranger.id, auth_session.id, test_settings)

    response = await client.get(
        f"/api/v1/media/{asset.id}", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404
    preview = await client.get(
        f"/api/v1/media/{asset.id}/preview", headers={"Authorization": f"Bearer {token}"}
    )
    assert preview.status_code == 404


def test_drive_folder_creation_is_idempotent(monkeypatch):
    records = {}
    creates = []

    class Request:
        def __init__(self, action):
            self.action = action

        def execute(self, num_retries=0):
            return self.action()

    class Files:
        def list(self, q, **kwargs):
            kind = q.split("dayloomKind' and value='")[1].split("'")[0]
            return Request(lambda: {"files": [records[kind]] if kind in records else []})

        def create(self, body, **kwargs):
            def action():
                item = {"id": f"folder-{body['appProperties']['dayloomKind']}", **body}
                records[body["appProperties"]["dayloomKind"]] = item
                creates.append(item)
                return item

            return Request(action)

    class Service:
        def files(self):
            return Files()

    monkeypatch.setattr(
        "app.integrations.storage.google_drive._drive", lambda credentials: Service()
    )
    storage = GoogleDriveStorage(_credentials(), uuid.uuid4())

    first = storage._create_or_get_folder("Dayloom", "root", None)
    second = storage._create_or_get_folder("Dayloom", "root", None)

    assert first == second
    assert len(creates) == 1


@pytest.mark.asyncio
async def test_drive_hierarchy_creates_each_folder_once(monkeypatch):
    records = {}
    creates = []

    class Request:
        def __init__(self, action):
            self.action = action

        def execute(self, num_retries=0):
            return self.action()

    class Files:
        def list(self, q, **kwargs):
            kind = q.split("dayloomKind' and value='")[1].split("'")[0]
            return Request(lambda: {"files": [records[kind]] if kind in records else []})

        def create(self, body, **kwargs):
            def action():
                item = {"id": f"folder-{body['appProperties']['dayloomKind']}", **body}
                records[body["appProperties"]["dayloomKind"]] = item
                creates.append(item)
                return item

            return Request(action)

    class Service:
        def files(self):
            return Files()

    async def run_inline(function, *args):
        return function(*args)

    monkeypatch.setattr(
        "app.integrations.storage.google_drive._drive", lambda credentials: Service()
    )
    monkeypatch.setattr("app.integrations.storage.google_drive.asyncio.to_thread", run_inline)
    storage = GoogleDriveStorage(_credentials(), uuid.uuid4())

    folders = await storage.ensure_folder_hierarchy()
    repeated = await storage.ensure_folder_hierarchy(folders)

    assert set(folders) == {"root", "originals", "photo", "video", "audio"}
    assert repeated == folders
    assert len(creates) == 5
