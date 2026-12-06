"""Story route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/stories", tags=["stories"])


@router.get("")
async def list_stories() -> None:
    raise HTTPException(status_code=501, detail="Stories are not implemented")
