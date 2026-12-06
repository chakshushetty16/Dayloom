"""User-owned editable Studio designs and revisions."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.media import JSON_VALUE
from app.models.user import User

if TYPE_CHECKING:
    from app.models.template import Template


class Design(TimestampMixin, Base):
    __tablename__ = "designs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'generating', 'completed', 'failed')", name="design_status_values"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    template_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("templates.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[dict] = mapped_column(JSON_VALUE, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="draft", server_default="draft", nullable=False
    )
    user: Mapped[User] = relationship(back_populates="designs")
    template: Mapped["Template | None"] = relationship(back_populates="designs")
    revisions: Mapped[list["DesignRevision"]] = relationship(
        back_populates="design", cascade="all, delete-orphan", passive_deletes=True
    )


class DesignRevision(Base):
    __tablename__ = "design_revisions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    design_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("designs.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSON_VALUE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    design: Mapped[Design] = relationship(back_populates="revisions")
