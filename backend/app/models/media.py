"""Media references and flexible extracted metadata; binary data stays in storage."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base, TimestampMixin
from app.models.user import User

if TYPE_CHECKING:
    from app.models.memory import MemoryItemMedia

JSON_VALUE = JSON().with_variant(JSONB(), "postgresql")


class MediaAsset(TimestampMixin, Base):
    __tablename__ = "media_assets"
    __table_args__ = (
        Index("ix_media_assets_user_captured_at", "user_id", "captured_at"),
        CheckConstraint(
            "processing_status IN ('uploaded', 'processing', 'processed', 'failed')",
            name="processing_status_values",
        ),
        CheckConstraint("file_size > 0", name="file_size_positive"),
        CheckConstraint("category IN ('photo', 'video', 'audio')", name="media_category_values"),
        Index("ix_media_assets_user_idempotency_key", "user_id", "idempotency_key", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    storage_file_id: Mapped[str] = mapped_column(String(512), nullable=False)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_status: Mapped[str] = mapped_column(
        String(20), default="uploaded", server_default="uploaded", nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    content_sha256: Mapped[str | None] = mapped_column(String(64))

    user: Mapped[User] = relationship(back_populates="media_assets")
    metadata_record: Mapped["MediaMetadata | None"] = relationship(
        back_populates="media", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )
    memory_links: Mapped[list["MemoryItemMedia"]] = relationship(
        back_populates="media", cascade="all, delete-orphan", passive_deletes=True
    )


class MediaMetadata(Base):
    __tablename__ = "media_metadata"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    media_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media_assets.id", ondelete="CASCADE"), unique=True, index=True
    )
    metadata_json: Mapped[dict] = mapped_column(
        "metadata", JSON_VALUE, default=dict, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    media: Mapped[MediaAsset] = relationship(back_populates="metadata_record")
