"""Template Studio route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/studio", tags=["studio"])


@router.get("/templates")
async def list_templates() -> None:
    raise HTTPException(status_code=501, detail="Template Studio is not implemented")
