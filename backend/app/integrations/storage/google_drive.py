"""Google Drive storage adapter contract, intentionally not connected to the API."""

from collections.abc import Mapping


class GoogleDriveStorage:
    """Adapter placeholder; methods fail explicitly until OAuth credentials are wired."""

    @staticmethod
    def _unavailable() -> NotImplementedError:
        return NotImplementedError("Google Drive operations are not configured")

    async def upload(self, filename: str, content: bytes, mime_type: str) -> str:
        raise self._unavailable()

    async def delete(self, storage_file_id: str) -> None:
        raise self._unavailable()

    async def get_metadata(self, storage_file_id: str) -> Mapping[str, object]:
        raise self._unavailable()

    async def get_download_url(self, storage_file_id: str) -> str:
        raise self._unavailable()
