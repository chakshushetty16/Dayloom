"""Journal collections, items, media membership, questions, and user answers."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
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
    user: Mapped[User] = relationship(back_populates="collections")
    items: Mapped[list["MemoryItem"]] = relationship(
        back_populates="collection", cascade="all, delete-orphan", passive_deletes=True
    )
    questions: Mapped[list["MemoryQuestion"]] = relationship(
        back_populates="collection", cascade="all, delete-orphan", passive_deletes=True
    )
    stories: Mapped[list["Story"]] = relationship(back_populates="collection", passive_deletes=True)


class MemoryItem(TimestampMixin, Base):
    __tablename__ = "memory_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    collection_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("memory_collections.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column(
        "metadata", JSON_VALUE, default=dict, nullable=False
    )
    collection: Mapped[MemoryCollection] = relationship(back_populates="items")
    media_links: Mapped[list["MemoryItemMedia"]] = relationship(
        back_populates="memory_item", cascade="all, delete-orphan", passive_deletes=True
    )


class MemoryItemMedia(Base):
    __tablename__ = "memory_item_media"
    __table_args__ = (UniqueConstraint("memory_item_id", "position"),)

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


class MemoryQuestion(Base):
    __tablename__ = "memory_questions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    collection_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("memory_collections.id", ondelete="CASCADE"), index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(
        String(40), default="open", server_default="open", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    collection: Mapped[MemoryCollection] = relationship(back_populates="questions")
    answers: Mapped[list["MemoryAnswer"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", passive_deletes=True
    )


class MemoryAnswer(TimestampMixin, Base):
    __tablename__ = "memory_answers"
    __table_args__ = (UniqueConstraint("question_id", "user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("memory_questions.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    question: Mapped[MemoryQuestion] = relationship(back_populates="answers")
