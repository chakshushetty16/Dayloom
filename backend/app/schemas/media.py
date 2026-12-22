"""Media upload and ownership-safe response schemas."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MediaCreate(BaseModel):
    original_filename: str = Field(min_length=1, max_length=512)
    mime_type: str = Field(min_length=1, max_length=255)
    file_size: int = Field(gt=0)


class MediaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    media_id: uuid.UUID = Field(validation_alias="id")
    filename: str = Field(validation_alias="original_filename")
    mime_type: str
    file_size: int
    category: Literal["photo", "video", "audio"]
    captured_at: datetime | None
    processing_status: Literal["uploaded", "processing", "processed", "failed"]
    created_at: datetime


class MediaPage(BaseModel):
    items: list[MediaRead]
    total: int
    page: int
    page_size: int


class MediaListFilters(BaseModel):
    category: Literal["photo", "video", "audio"] | None = None
    processing_status: Literal["uploaded", "processing", "processed", "failed"] | None = None
    captured_from: date | None = None
    captured_to: date | None = None
