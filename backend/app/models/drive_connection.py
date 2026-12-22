"""Separate Google Drive grant; credentials column accepts ciphertext only."""

import uuid

from sqlalchemy import ForeignKey, LargeBinary, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base, TimestampMixin
from app.models.user import User


class DriveConnection(TimestampMixin, Base):
    __tablename__ = "drive_connections"
    __table_args__ = (UniqueConstraint("user_id", name="uq_drive_connections_user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    encrypted_credentials: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    drive_folder_id: Mapped[str | None] = mapped_column(String(255))
    folders: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        default=dict,
        server_default=text("'{}'"),
        nullable=False,
    )
    connection_status: Mapped[str] = mapped_column(
        String(32), default="disconnected", server_default="disconnected", nullable=False
    )
    user: Mapped[User] = relationship(back_populates="drive_connections")
