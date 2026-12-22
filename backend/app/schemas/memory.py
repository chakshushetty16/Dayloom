"""Request and response schemas for the personal journal API."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CollectionType = Literal["day", "week", "month", "trip"]
QuestionType = Literal["text", "long_text", "date", "location", "multiple_choice"]


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class CollectionCreate(Schema):
    title: str = Field(min_length=1, max_length=255)
    collection_type: CollectionType
    description: str | None = None
    start_date: date
    end_date: date | None = None
    cover_media_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_range(self):
        _validate_collection_dates(self.collection_type, self.start_date, self.end_date)
        return self


class CollectionUpdate(Schema):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    collection_type: CollectionType | None = None
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    cover_media_id: uuid.UUID | None = None


class CollectionRead(Schema):
    id: uuid.UUID
    title: str
    collection_type: CollectionType
    description: str | None
    start_date: date | None
    end_date: date | None
    cover_media_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    item_count: int = 0


class CollectionPage(Schema):
    items: list[CollectionRead]
    total: int
    page: int
    page_size: int


class MediaReference(Schema):
    media_id: uuid.UUID
    filename: str
    mime_type: str
    category: Literal["photo", "video", "audio"]
    file_size: int
    captured_at: datetime | None
    metadata: dict[str, Any] = Field(default_factory=dict)
    position: int
    preview_url: str


class MemoryCreate(Schema):
    title: str = Field(min_length=1, max_length=255)
    collection_id: uuid.UUID | None = None
    description: str | None = None
    notes: str | None = None
    memory_date: date
    started_at: datetime | None = None
    ended_at: datetime | None = None
    location_name: str | None = Field(default=None, max_length=255)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_times(self):
        if self.started_at and self.ended_at and self.ended_at < self.started_at:
            raise ValueError("ended_at must be at or after started_at")
        return self


class MemoryUpdate(Schema):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    collection_id: uuid.UUID | None = None
    description: str | None = None
    notes: str | None = None
    memory_date: date | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    location_name: str | None = Field(default=None, max_length=255)
    metadata: dict[str, Any] | None = None


class MemoryRead(Schema):
    id: uuid.UUID
    user_id: uuid.UUID
    collection_id: uuid.UUID | None
    title: str
    description: str | None
    notes: str | None
    memory_date: date
    started_at: datetime | None
    ended_at: datetime | None
    location_name: str | None
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    media: list[MediaReference] = Field(default_factory=list)
    collection: CollectionRead | None = None
    questions: list["QuestionRead"] = Field(default_factory=list)


class MemoryPage(Schema):
    items: list[MemoryRead]
    total: int
    page: int
    page_size: int


class AttachMedia(Schema):
    media_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class ReorderMedia(Schema):
    media_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class QuestionCreate(Schema):
    question_text: str = Field(min_length=1, max_length=2000)
    question_type: QuestionType = "text"
    options: list[str] | None = Field(default=None, max_length=50)
    display_order: int = Field(default=0, ge=0, le=10000)
    is_required: bool = False

    @model_validator(mode="after")
    def validate_options(self):
        if self.question_type == "multiple_choice":
            if not self.options or any(not item.strip() for item in self.options):
                raise ValueError("multiple_choice questions need non-empty options")
            if len(set(self.options)) != len(self.options):
                raise ValueError("multiple_choice options must be unique")
        elif self.options is not None:
            raise ValueError("options are only valid for multiple_choice questions")
        return self


class QuestionUpdate(Schema):
    question_text: str | None = Field(default=None, min_length=1, max_length=2000)
    question_type: QuestionType | None = None
    options: list[str] | None = Field(default=None, max_length=50)
    display_order: int | None = Field(default=None, ge=0, le=10000)
    is_required: bool | None = None


class QuestionRead(Schema):
    id: uuid.UUID
    memory_item_id: uuid.UUID
    question_text: str
    question_type: QuestionType
    options: list[str] | None
    display_order: int
    is_required: bool
    created_at: datetime
    updated_at: datetime


class AnswerPut(Schema):
    answer_text: str = Field(min_length=1, max_length=20000)
    answer_data: dict[str, Any] | None = None


class AnswerRead(Schema):
    id: uuid.UUID
    question_id: uuid.UUID
    user_id: uuid.UUID
    answer_text: str
    answer_data: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class QuestionAnswerRead(Schema):
    question: QuestionRead
    answer: AnswerRead | None


def _validate_collection_dates(kind: CollectionType, start: date, end: date | None) -> None:
    if kind == "day":
        if end not in (None, start):
            raise ValueError("day collections must cover one day")
    elif kind == "week":
        if start.weekday() != 0:
            raise ValueError("week collections must start on Monday")
        if end not in (None, date.fromordinal(start.toordinal() + 6)):
            raise ValueError("week collections must end on Sunday")
    elif kind == "month":
        import calendar

        last_day = calendar.monthrange(start.year, start.month)[1]
        if start.day != 1:
            raise ValueError("month collections must start on the first day of the month")
        expected_end = date(start.year, start.month, last_day)
        if end not in (None, expected_end):
            raise ValueError("month collections must end on the last day of the month")
    elif kind == "trip" and end is not None and end < start:
        raise ValueError("trip end_date must be on or after start_date")


MemoryRead.model_rebuild()
