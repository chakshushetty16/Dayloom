"""Persisted background-work lifecycle records."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.media import JSON_VALUE
from app.models.user import User


class GenerationJob(TimestampMixin, Base):
    __tablename__ = "generation_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
            name="job_status_values",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    job_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default="queued", server_default="queued", nullable=False, index=True
    )
    input_data: Mapped[dict] = mapped_column(JSON_VALUE, default=dict, nullable=False)
    result: Mapped[dict | None] = mapped_column(JSON_VALUE)
    error_message: Mapped[str | None] = mapped_column(Text)
    user: Mapped[User] = relationship(back_populates="generation_jobs")
