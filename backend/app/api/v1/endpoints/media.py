"""Media route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/media", tags=["media"])


@router.post("/uploads")
async def create_upload() -> None:
    raise HTTPException(status_code=501, detail="Media uploads are not implemented")
