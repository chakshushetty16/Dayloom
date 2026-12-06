"""Media contract schemas."""

from pydantic import BaseModel, Field


class MediaCreate(BaseModel):
    original_filename: str = Field(min_length=1, max_length=512)
    mime_type: str = Field(min_length=1, max_length=255)
    file_size: int = Field(gt=0)
