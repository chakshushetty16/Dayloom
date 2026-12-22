"""Journal collections, moments, media links, contextual questions and answers."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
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
    from app.models.media import MediaAsset
    from app.models.story import Story


class MemoryCollection(TimestampMixin, Base):
    __tablename__ = "memory_collections"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_memory_collections_id_user_id"),
        CheckConstraint(
            "collection_type IN ('day', 'week', 'month', 'trip')", name="collection_type_values"
        ),
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="date_range_valid",
        ),
        Index("ix_memory_collections_user_dates", "user_id", "start_date", "end_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    collection_type: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    cover_media_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("media_assets.id", ondelete="SET NULL"), index=True
    )

    user: Mapped[User] = relationship(back_populates="collections")
    cover_media: Mapped["MediaAsset | None"] = relationship(foreign_keys=[cover_media_id])
    items: Mapped[list["MemoryItem"]] = relationship(
        back_populates="collection", passive_deletes=True
    )
    questions: Mapped[list["MemoryQuestion"]] = relationship(
        back_populates="collection", cascade="all, delete-orphan", passive_deletes=True
    )
    stories: Mapped[list["Story"]] = relationship(back_populates="collection", passive_deletes=True)


class MemoryItem(TimestampMixin, Base):
    __tablename__ = "memory_items"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_memory_items_id_user_id"),
        CheckConstraint(
            "ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at",
            name="time_range_valid",
        ),
        Index("ix_memory_items_user_date", "user_id", "memory_date", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    collection_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("memory_collections.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    memory_date: Mapped[date] = mapped_column(Date, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    location_name: Mapped[str | None] = mapped_column(String(255))
    metadata_json: Mapped[dict] = mapped_column(
        "metadata", JSON_VALUE, default=dict, nullable=False
    )

    user: Mapped[User] = relationship()
    collection: Mapped[MemoryCollection | None] = relationship(back_populates="items")
    media_links: Mapped[list["MemoryItemMedia"]] = relationship(
        back_populates="memory_item",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MemoryItemMedia.position",
    )
    questions: Mapped[list["MemoryQuestion"]] = relationship(
        back_populates="memory_item",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MemoryQuestion.display_order",
    )


class MemoryItemMedia(Base):
    __tablename__ = "memory_item_media"
    __table_args__ = (
        UniqueConstraint("memory_item_id", "position", name="uq_memory_item_media_position"),
        UniqueConstraint("memory_item_id", "media_id", name="uq_memory_item_media_media"),
        CheckConstraint("position >= 0", name="position_nonnegative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    memory_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("memory_items.id", ondelete="CASCADE"), index=True
    )
    media_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media_assets.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    memory_item: Mapped[MemoryItem] = relationship(back_populates="media_links")
    media: Mapped["MediaAsset"] = relationship(back_populates="memory_links")


class MemoryQuestion(TimestampMixin, Base):
    __tablename__ = "memory_questions"
    __table_args__ = (
        CheckConstraint(
            "question_type IN ('text', 'long_text', 'date', 'location', 'multiple_choice')",
            name="question_type_values",
        ),
        CheckConstraint(
            "memory_item_id IS NOT NULL OR collection_id IS NOT NULL", name="parent_required"
        ),
        Index("ix_memory_questions_item_order", "memory_item_id", "display_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    memory_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("memory_items.id", ondelete="CASCADE"), index=True
    )
    # Retained for compatibility with any legacy collection-level questions.
    collection_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("memory_collections.id", ondelete="CASCADE"), index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(
        String(40), default="text", server_default="text", nullable=False
    )
    options: Mapped[list | None] = mapped_column(JSON_VALUE)
    display_order: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    is_required: Mapped[bool] = mapped_column(default=False, server_default="false", nullable=False)
    memory_item: Mapped[MemoryItem | None] = relationship(back_populates="questions")
    collection: Mapped[MemoryCollection | None] = relationship(back_populates="questions")
    answers: Mapped[list["MemoryAnswer"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", passive_deletes=True
    )


class MemoryAnswer(TimestampMixin, Base):
    __tablename__ = "memory_answers"
    __table_args__ = (
        UniqueConstraint("question_id", "user_id", name="uq_memory_answers_question_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("memory_questions.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    answer_data: Mapped[dict | None] = mapped_column(JSON_VALUE)
    question: Mapped[MemoryQuestion] = relationship(back_populates="answers")
