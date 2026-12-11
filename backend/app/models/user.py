"""User accounts."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.auth_session import AuthSession
    from app.models.design import Design
    from app.models.drive_connection import DriveConnection
    from app.models.job import GenerationJob
    from app.models.media import MediaAsset
    from app.models.memory import MemoryCollection
    from app.models.oauth_account import OAuthAccount
    from app.models.story import Story


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(200))
    avatar_url: Mapped[str | None] = mapped_column(String(2048))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )

    oauth_accounts: Mapped[list["OAuthAccount"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    auth_sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    drive_connections: Mapped[list["DriveConnection"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    media_assets: Mapped[list["MediaAsset"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    collections: Mapped[list["MemoryCollection"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    stories: Mapped[list["Story"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    designs: Mapped[list["Design"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    generation_jobs: Mapped[list["GenerationJob"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
