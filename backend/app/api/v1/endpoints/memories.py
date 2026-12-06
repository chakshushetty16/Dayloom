"""Memory Journal route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("/collections")
async def list_collections() -> None:
    raise HTTPException(status_code=501, detail="Memory collections are not implemented")
