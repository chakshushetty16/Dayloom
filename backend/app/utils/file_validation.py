"""Conservative upload validation helpers."""

from fastapi import HTTPException, UploadFile

ALLOWED_MEDIA_PREFIXES = ("image/", "video/", "audio/")


def validate_upload_metadata(filename: str, mime_type: str, size: int, max_size: int) -> None:
    if not filename or filename in {".", ".."}:
        raise HTTPException(status_code=400, detail="A valid filename is required")
    if not mime_type.startswith(ALLOWED_MEDIA_PREFIXES):
        raise HTTPException(status_code=415, detail="Unsupported media type")
    if size <= 0 or size > max_size:
        raise HTTPException(status_code=413, detail="File size is outside the allowed range")


async def validate_upload(file: UploadFile, size: int, max_size: int) -> None:
    validate_upload_metadata(file.filename or "", file.content_type or "", size, max_size)
