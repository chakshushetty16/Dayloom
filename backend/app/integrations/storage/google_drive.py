"""Google Drive v3 adapter using resumable uploads and authenticated downloads."""

import asyncio
import tempfile
from collections.abc import Mapping
from typing import Any, BinaryIO
from urllib.parse import quote
from uuid import UUID

from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload


class DriveOperationError(RuntimeError):
    """A Google Drive operation failed; details are intentionally not returned."""


class DriveAuthorizationError(DriveOperationError):
    """The Drive grant expired, was revoked, or lacks the required scope."""


def _drive(credentials: Credentials):
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def _execute(request):
    try:
        return request.execute(num_retries=3)
    except RefreshError as exc:
        raise DriveAuthorizationError("Google Drive authorization needs to be renewed") from exc
    except HttpError as exc:
        if exc.status in {401, 403}:
            raise DriveAuthorizationError("Google Drive authorization needs to be renewed") from exc
        raise DriveOperationError("Google Drive request failed") from exc
    except Exception as exc:
        raise DriveOperationError("Google Drive request failed") from exc


class GoogleDriveStorage:
    """Drive operations bound to the credentials and account owner for one request."""

    FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"
    CHUNK_SIZE = 8 * 1024 * 1024

    def __init__(self, credentials: Credentials, owner_id: UUID):
        self.credentials = credentials
        self.owner_id = str(owner_id)

    def _owner_query(self, kind: str) -> str:
        owner = quote(self.owner_id, safe="")
        kind = quote(kind, safe="")
        return (
            "trashed = false and appProperties has "
            f"{{ key='dayloomOwner' and value='{owner}' }} and appProperties has "
            f"{{ key='dayloomKind' and value='{kind}' }}"
        )

    async def create_folder(
        self, name: str, *, kind: str, parent_id: str | None = None
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self._create_or_get_folder, name, kind, parent_id)

    def _create_or_get_folder(self, name: str, kind: str, parent_id: str | None) -> dict[str, Any]:
        service = _drive(self.credentials)
        query = self._owner_query(kind)
        if parent_id:
            query += f" and '{parent_id}' in parents"
        else:
            query += " and 'root' in parents"
        result = _execute(
            service.files().list(
                q=query,
                pageSize=10,
                orderBy="createdTime",
                fields="files(id,name,mimeType,parents,appProperties,trashed)",
                spaces="drive",
            )
        )
        matches = result.get("files", [])
        if matches:
            return matches[0]
        metadata = {
            "name": name,
            "mimeType": self.FOLDER_MIME_TYPE,
            "appProperties": {"dayloomOwner": self.owner_id, "dayloomKind": kind},
        }
        if parent_id:
            metadata["parents"] = [parent_id]
        return _execute(
            service.files().create(
                body=metadata,
                fields="id,name,mimeType,parents,appProperties,trashed",
            )
        )

    async def ensure_folder_hierarchy(
        self, folders: Mapping[str, str] | None = None
    ) -> dict[str, str]:
        saved = dict(folders or {})
        root = await self.create_folder("Dayloom", kind="root")
        originals = await self.create_folder(
            "Original Media", kind="originals", parent_id=root["id"]
        )
        result = {"root": root["id"], "originals": originals["id"]}
        for category, label in (("photo", "Photos"), ("video", "Videos"), ("audio", "Voice Notes")):
            item = await self.create_folder(label, kind=category, parent_id=originals["id"])
            result[category] = item["id"]
        # Keep the root id in the existing compatibility column; folder ids are persisted too.
        result.update({key: value for key, value in saved.items() if key not in result})
        return result

    async def upload_file(
        self,
        stream: BinaryIO,
        *,
        filename: str,
        mime_type: str,
        file_size: int,
        parent_id: str,
        media_id: UUID,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            self._upload_file,
            stream,
            filename,
            mime_type,
            file_size,
            parent_id,
            str(media_id),
        )

    def _upload_file(self, stream, filename, mime_type, file_size, parent_id, media_id):
        stream.seek(0)
        media = MediaIoBaseUpload(
            stream,
            mimetype=mime_type,
            chunksize=self.CHUNK_SIZE,
            resumable=True,
        )
        request = (
            _drive(self.credentials)
            .files()
            .create(
                body={
                    "name": filename,
                    "parents": [parent_id],
                    "appProperties": {
                        "dayloomOwner": self.owner_id,
                        "dayloomKind": "media",
                        "dayloomMediaId": media_id,
                    },
                    "properties": {"dayloomMediaId": media_id},
                },
                media_body=media,
                fields="id,name,mimeType,size,createdTime,modifiedTime,parents,webContentLink,appProperties,trashed",
            )
        )
        return _execute(request)

    async def find_media_file(self, media_id: UUID) -> dict[str, Any] | None:
        return await asyncio.to_thread(self._find_media_file, str(media_id))

    def _find_media_file(self, media_id: str):
        service = _drive(self.credentials)
        query = (
            self._owner_query("media")
            + f" and appProperties has {{ key='dayloomMediaId' and value='{media_id}' }}"
        )
        result = _execute(
            service.files().list(
                q=query,
                pageSize=2,
                orderBy="createdTime",
                fields="files(id,name,mimeType,size,createdTime,parents,appProperties,trashed)",
                spaces="drive",
            )
        )
        files = result.get("files", [])
        return files[0] if files else None

    async def get_file_metadata(self, storage_file_id: str) -> Mapping[str, Any]:
        return await asyncio.to_thread(self._get_file_metadata, storage_file_id)

    def _get_file_metadata(self, storage_file_id: str):
        return _execute(
            _drive(self.credentials)
            .files()
            .get(
                fileId=storage_file_id,
                fields="id,name,mimeType,size,createdTime,modifiedTime,parents,webContentLink,appProperties,trashed",
            )
        )

    async def get_file(self, storage_file_id: str, *, max_memory_bytes: int = 8 * 1024 * 1024):
        return await asyncio.to_thread(self._get_file, storage_file_id, max_memory_bytes)

    def _get_file(self, storage_file_id: str, max_memory_bytes: int):
        destination = tempfile.SpooledTemporaryFile(max_size=max_memory_bytes, mode="w+b")
        request = _drive(self.credentials).files().get_media(fileId=storage_file_id)
        downloader = MediaIoBaseDownload(destination, request, chunksize=self.CHUNK_SIZE)
        try:
            done = False
            while not done:
                _, done = downloader.next_chunk(num_retries=3)
            destination.seek(0)
            return destination
        except Exception:
            destination.close()
            raise DriveOperationError("Google Drive download failed") from None

    async def delete_file(self, storage_file_id: str) -> None:
        await asyncio.to_thread(self._delete_file, storage_file_id)

    def _delete_file(self, storage_file_id: str) -> None:
        try:
            _drive(self.credentials).files().delete(fileId=storage_file_id).execute(num_retries=3)
        except HttpError as exc:
            if exc.status != 404:
                if exc.status in {401, 403}:
                    raise DriveAuthorizationError(
                        "Google Drive authorization needs to be renewed"
                    ) from exc
                raise DriveOperationError("Google Drive request failed") from exc
        except RefreshError as exc:
            raise DriveAuthorizationError("Google Drive authorization needs to be renewed") from exc
        except DriveOperationError:
            raise
        except Exception as exc:
            raise DriveOperationError("Google Drive request failed") from exc

    async def list_files(
        self, *, parent_id: str, page_size: int = 100, page_token: str | None = None
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self._list_files, parent_id, page_size, page_token)

    def _list_files(self, parent_id: str, page_size: int, page_token: str | None):
        query = self._owner_query("media") + f" and '{parent_id}' in parents"
        return _execute(
            _drive(self.credentials)
            .files()
            .list(
                q=query,
                pageSize=min(max(page_size, 1), 1000),
                pageToken=page_token,
                orderBy="createdTime desc",
                fields="nextPageToken,files(id,name,mimeType,size,createdTime,modifiedTime,parents,appProperties,trashed)",
                spaces="drive",
            )
        )

    async def get_download_url(self, storage_file_id: str) -> str:
        # Internal authenticated Drive endpoint; never return it directly to a client.
        await self.get_file_metadata(storage_file_id)
        return (
            f"https://www.googleapis.com/drive/v3/files/{quote(storage_file_id, safe='')}?alt=media"
        )
