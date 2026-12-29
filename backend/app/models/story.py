"""Editable generated story documents and immutable revisions."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.media import JSON_VALUE
from app.models.user import User

if TYPE_CHECKING:
    from app.models.memory import MemoryCollection, MemoryItem


class Story(TimestampMixin, Base):
    __tablename__ = "stories"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'generating', 'completed', 'failed')", name="story_status_values"
        ),
        CheckConstraint(
            "story_type IN ('personal_memory', 'short_memory', 'detailed_journal', "
            "'trip_story', 'recap')",
            name="story_type_values",
        ),
        CheckConstraint(
            "tone IN ('natural', 'warm', 'nostalgic', 'conversational', 'reflective', "
            "'simple', 'descriptive')",
            name="story_tone_values",
        ),
        CheckConstraint(
            "narration_style IN ('first_person', 'third_person')",
            name="story_narration_style_values",
        ),
        CheckConstraint(
            "length IN ('short', 'medium', 'long')",
            name="story_length_values",
        ),
        Index("ix_stories_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    memory_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("memory_items.id", ondelete="SET NULL"), index=True
    )
    collection_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("memory_collections.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    story_type: Mapped[str] = mapped_column(
        String(40), default="personal_memory", server_default="personal_memory", nullable=False
    )
    content: Mapped[dict] = mapped_column(JSON_VALUE, default=dict, nullable=False)
    plain_text: Mapped[str | None] = mapped_column(Text)
    tone: Mapped[str] = mapped_column(
        String(40), default="natural", server_default="natural", nullable=False
    )
    narration_style: Mapped[str] = mapped_column(
        String(20), default="first_person", server_default="first_person", nullable=False
    )
    length: Mapped[str] = mapped_column(
        String(20), default="medium", server_default="medium", nullable=False
    )
    language: Mapped[str] = mapped_column(
        String(32), default="en", server_default="en", nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="draft", server_default="draft", nullable=False
    )
    provider: Mapped[str | None] = mapped_column(String(40))
    model: Mapped[str | None] = mapped_column(String(120))
    generation_metadata: Mapped[dict] = mapped_column(
        JSON_VALUE, default=dict, server_default="{}", nullable=False
    )

    user: Mapped[User] = relationship(back_populates="stories")
    memory_item: Mapped["MemoryItem | None"] = relationship(foreign_keys=[memory_item_id])
    collection: Mapped["MemoryCollection | None"] = relationship(back_populates="stories")
    revisions: Mapped[list["StoryRevision"]] = relationship(
        back_populates="story",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="StoryRevision.version",
    )


class StoryRevision(Base):
    __tablename__ = "story_revisions"
    __table_args__ = (
        UniqueConstraint("story_id", "version", name="uq_story_revisions_story_version"),
        CheckConstraint(
            "change_type IN ('generated', 'manual_edit', 'regenerated', "
            "'section_improved', 'restored')",
            name="story_revision_change_type_values",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    story_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stories.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSON_VALUE, nullable=False)
    plain_text: Mapped[str | None] = mapped_column(Text)
    change_type: Mapped[str] = mapped_column(
        String(40), default="generated", server_default="generated", nullable=False
    )
    provider: Mapped[str | None] = mapped_column(String(40))
    model: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    story: Mapped[Story] = relationship(back_populates="revisions")
