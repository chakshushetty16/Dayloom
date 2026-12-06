"""Liveness and optional database readiness endpoint."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from app.db.session import get_session_factory

router = APIRouter(tags=["health"])


@router.get("/health", summary="Check application and database health")
async def health() -> dict[str, str]:
    factory = get_session_factory()
    if factory is None:
        return {"status": "healthy", "database": "not_configured", "service": "dayloom-backend"}
    try:
        async with factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "healthy", "database": "connected", "service": "dayloom-backend"}
