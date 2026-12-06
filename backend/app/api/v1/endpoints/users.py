"""User route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def current_user() -> None:
    raise HTTPException(status_code=501, detail="User sessions are not implemented")
