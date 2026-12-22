"""Liveness and optional database readiness endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import get_session_factory

router = APIRouter(tags=["health"])


@router.get("/health", summary="Check application and database health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    if not settings.database_url_value:
        return {"status": "healthy", "database": "not_configured", "service": "dayloom-backend"}
    factory = get_session_factory()
    if factory is None:
        return {"status": "healthy", "database": "not_configured", "service": "dayloom-backend"}
    try:
        async with factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "healthy", "database": "connected", "service": "dayloom-backend"}
