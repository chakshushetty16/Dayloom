"""SQLAlchemy models; importing this module registers all metadata for Alembic."""

from app.models.auth_session import AuthSession, OAuthState
from app.models.design import Design, DesignRevision
from app.models.drive_connection import DriveConnection
from app.models.job import GenerationJob
from app.models.media import MediaAsset, MediaMetadata
from app.models.memory import (
    MemoryAnswer,
    MemoryCollection,
    MemoryItem,
    MemoryItemMedia,
    MemoryQuestion,
)
from app.models.oauth_account import OAuthAccount
from app.models.story import Story, StoryRevision
from app.models.template import Template
from app.models.user import User

__all__ = [
    "Design",
    "DesignRevision",
    "DriveConnection",
    "AuthSession",
    "OAuthState",
    "GenerationJob",
    "MediaAsset",
    "MediaMetadata",
    "MemoryAnswer",
    "MemoryCollection",
    "MemoryItem",
    "MemoryItemMedia",
    "MemoryQuestion",
    "OAuthAccount",
    "Story",
    "StoryRevision",
    "Template",
    "User",
]
