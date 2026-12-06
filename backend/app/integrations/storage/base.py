"""Provider-agnostic asynchronous storage interface."""

from collections.abc import Mapping
from typing import Protocol


class StorageProvider(Protocol):
    async def upload(self, filename: str, content: bytes, mime_type: str) -> str: ...

    async def delete(self, storage_file_id: str) -> None: ...

    async def get_metadata(self, storage_file_id: str) -> Mapping[str, object]: ...

    async def get_download_url(self, storage_file_id: str) -> str: ...
