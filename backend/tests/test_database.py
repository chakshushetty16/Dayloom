from sqlalchemy.orm import configure_mappers

from app import models  # noqa: F401
from app.core.config import Settings
from app.db import session as db_session
from app.db.base import Base
from app.db.session import create_engine_for_url, get_session_factory


def test_session_factory_is_not_created_without_database(monkeypatch):
    monkeypatch.setattr(db_session, "get_settings", lambda: Settings(_env_file=None))
    get_session_factory.cache_clear()

    assert get_session_factory() is None
    get_session_factory.cache_clear()


def test_models_register_tables_and_relationships():
    configure_mappers()

    assert {
        "users",
        "oauth_accounts",
        "drive_connections",
        "media_assets",
        "media_metadata",
        "memory_collections",
        "memory_items",
        "memory_item_media",
        "memory_questions",
        "memory_answers",
        "stories",
        "story_revisions",
        "templates",
        "designs",
        "design_revisions",
        "generation_jobs",
        "auth_sessions",
        "oauth_states",
    } == set(Base.metadata.tables)


def test_async_engine_uses_psycopg_dialect():
    engine = create_engine_for_url("postgresql+psycopg://user:pass@localhost/dayloom")

    assert engine.dialect.is_async
    assert engine.url.drivername == "postgresql+psycopg"
