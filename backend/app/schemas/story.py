"""Editable structured story contract schemas and generation API models."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

StoryType = Literal["personal_memory", "short_memory", "detailed_journal", "trip_story", "recap"]
StoryTone = Literal[
    "natural",
    "warm",
    "nostalgic",
    "conversational",
    "reflective",
    "simple",
    "descriptive",
]
NarrationStyle = Literal["first_person", "third_person"]
StoryLength = Literal["short", "medium", "long"]
StoryStatus = Literal["draft", "generating", "completed", "failed"]
RevisionChangeType = Literal[
    "generated", "manual_edit", "regenerated", "section_improved", "restored"
]


class StorySection(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    heading: str | None = Field(default=None, max_length=255)
    content: str = Field(min_length=1, max_length=12000)


class StoryContent(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    subtitle: str | None = Field(default=None, max_length=500)
    sections: list[StorySection] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def unique_section_ids(self) -> "StoryContent":
        ids = [section.id for section in self.sections]
        if len(ids) != len(set(ids)):
            raise ValueError("Story section IDs must be unique")
        return self

    def to_plain_text(self) -> str:
        parts = [self.title]
        if self.subtitle:
            parts.append(self.subtitle)
        for section in self.sections:
            if section.heading:
                parts.append(section.heading)
            parts.append(section.content)
        return "\n\n".join(p.strip() for p in parts if p and p.strip())


class StoryGenerateRequest(BaseModel):
    memory_item_id: uuid.UUID | None = None
    collection_id: uuid.UUID | None = None
    story_type: StoryType = "personal_memory"
    tone: StoryTone = "natural"
    narration_style: NarrationStyle = "first_person"
    length: StoryLength = "medium"
    language: str = Field(default="en", min_length=2, max_length=32)
    instructions: str | None = Field(default=None, max_length=1000)
    external_processing_consent: bool = False
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="after")
    def require_target(self) -> "StoryGenerateRequest":
        if bool(self.memory_item_id) == bool(self.collection_id):
            raise ValueError("Provide exactly one of memory_item_id or collection_id")
        return self


class StoryCreateDraftRequest(BaseModel):
    """Allow creating a manual draft story even when no AI provider is configured."""

    memory_item_id: uuid.UUID | None = None
    collection_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=255)
    story_type: StoryType = "personal_memory"
    tone: StoryTone = "natural"
    narration_style: NarrationStyle = "first_person"
    length: StoryLength = "medium"
    language: str = Field(default="en", min_length=2, max_length=32)
    content: StoryContent


class StoryUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: StoryContent | None = None
    tone: StoryTone | None = None
    narration_style: NarrationStyle | None = None
    length: StoryLength | None = None
    language: str | None = Field(default=None, min_length=2, max_length=32)
    status: Literal["draft", "completed"] | None = None

    @model_validator(mode="after")
    def require_change(self) -> "StoryUpdateRequest":
        if all(
            value is None
            for value in (
                self.title,
                self.content,
                self.tone,
                self.narration_style,
                self.length,
                self.language,
                self.status,
            )
        ):
            raise ValueError("Provide at least one field to update")
        return self


class StoryRegenerateRequest(BaseModel):
    story_type: StoryType | None = None
    tone: StoryTone | None = None
    narration_style: NarrationStyle | None = None
    length: StoryLength | None = None
    language: str | None = Field(default=None, min_length=2, max_length=32)
    instructions: str | None = Field(default=None, max_length=1000)
    external_processing_consent: bool = False
    confirm_overwrite: bool = False


class ImproveSectionRequest(BaseModel):
    section_id: str = Field(min_length=1, max_length=64)
    instruction: str | None = Field(default=None, max_length=1000)
    tone: StoryTone | None = None
    narration_style: NarrationStyle | None = None
    language: str | None = Field(default=None, min_length=2, max_length=32)
    external_processing_consent: bool = False


class StoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    memory_item_id: uuid.UUID | None
    collection_id: uuid.UUID | None
    title: str
    story_type: StoryType
    content: dict[str, Any]
    plain_text: str | None
    tone: StoryTone
    narration_style: NarrationStyle
    length: StoryLength
    language: str
    status: StoryStatus
    provider: str | None
    model: str | None
    generation_metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class StoryPage(BaseModel):
    items: list[StoryRead]
    total: int
    page: int
    page_size: int


class StoryRevisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    story_id: uuid.UUID
    version: int
    content: dict[str, Any]
    plain_text: str | None
    change_type: RevisionChangeType
    provider: str | None
    model: str | None
    created_at: datetime


class AIProviderStatusRead(BaseModel):
    configured: bool
    healthy: bool
    provider: str
    model: str
    is_external: bool
    consent_required: bool
    execution_mode: str
    detail: str | None = None


class StoryGenerationResponse(BaseModel):
    story: StoryRead
    job_id: uuid.UUID
    job_status: str
    provider: str | None = None
    model: str | None = None
