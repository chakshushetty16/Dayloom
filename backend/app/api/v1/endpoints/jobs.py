"""Background job status route namespace."""

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}")
async def get_job(job_id: str) -> None:
    raise HTTPException(status_code=501, detail="Background jobs are not implemented")
