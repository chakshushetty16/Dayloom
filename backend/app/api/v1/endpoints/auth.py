"""Authentication route namespace; flows require a reviewed OAuth/session design."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google")
async def google_sign_in() -> None:
    raise HTTPException(status_code=501, detail="Google sign-in is not configured")
