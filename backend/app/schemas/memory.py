"""Journal contract schemas."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class MemoryCollectionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    collection_type: Literal["day", "week", "month", "trip"]
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
