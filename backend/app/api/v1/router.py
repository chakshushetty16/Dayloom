"""Central API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    google_drive,
    health,
    jobs,
    media,
    memories,
    stories,
    studio,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(google_drive.router)
api_router.include_router(users.router)
api_router.include_router(media.router)
api_router.include_router(memories.router)
api_router.include_router(stories.router)
api_router.include_router(studio.router)
api_router.include_router(jobs.router)
