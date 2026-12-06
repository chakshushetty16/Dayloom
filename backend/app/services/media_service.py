"""Media use-case boundary, independent of a concrete storage provider."""

from app.integrations.storage.base import StorageProvider


class MediaService:
    def __init__(self, storage: StorageProvider) -> None:
        self.storage = storage
