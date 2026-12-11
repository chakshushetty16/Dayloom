"""Signature, extension, configured MIME, size, and filename validation."""

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import PurePosixPath

from fastapi import HTTPException, UploadFile

from app.core.config import Settings

EXTENSION_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heic",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
}


@dataclass(frozen=True)
class ValidatedUpload:
    filename: str
    mime_type: str
    category: str
    file_size: int


def safe_filename(filename: str) -> str:
    leaf = filename.replace("\\", "/").rsplit("/", 1)[-1]
    leaf = unicodedata.normalize("NFKC", leaf).strip().strip(".")
    leaf = re.sub(r"[^\w .()\-]", "_", leaf, flags=re.UNICODE)
    leaf = re.sub(r"\s+", " ", leaf).strip()
    if not leaf or leaf in {".", ".."}:
        raise HTTPException(status_code=400, detail="A valid filename is required")
    return leaf[:255]


def _detect_mime(header: bytes) -> str | None:
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        brands = header[8:32]
        if any(item in brands for item in (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1")):
            return "image/heic"
        if brand == b"qt  ":
            return "video/quicktime"
        if brand in {b"M4A ", b"M4B ", b"F4A ", b"F4B "}:
            return "audio/mp4"
        return "video/mp4"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "audio/wav"
    if header.startswith(b"ID3") or (
        len(header) > 1 and header[0] == 0xFF and header[1] & 0xE0 == 0xE0
    ):
        return "audio/mpeg"
    return None


async def validate_upload(file: UploadFile, settings: Settings) -> ValidatedUpload:
    filename = safe_filename(file.filename or "")
    extension = PurePosixPath(filename).suffix.lower()
    expected = EXTENSION_MIME.get(extension)
    if expected is None:
        raise HTTPException(status_code=415, detail="Unsupported file extension")
    stream = file.file
    stream.seek(0, os.SEEK_END)
    file_size = stream.tell()
    stream.seek(0)
    if file_size <= 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")
    if file_size > settings.max_upload_size_bytes:
        raise HTTPException(status_code=413, detail="File exceeds the configured upload limit")
    header = await file.read(64)
    await file.seek(0)
    actual = _detect_mime(header)
    if actual is None or actual != expected:
        raise HTTPException(
            status_code=415, detail="File contents do not match a supported media type"
        )
    supplied_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    allowed = set(settings.allowed_media_types)
    if actual not in allowed:
        raise HTTPException(status_code=415, detail="Media type is disabled by configuration")
    # Empty/octet-stream browser headers are accepted only after byte-signature validation.
    if supplied_type not in {
        "",
        "application/octet-stream",
        actual,
        "image/heif" if actual == "image/heic" else actual,
    }:
        raise HTTPException(status_code=415, detail="Content type does not match file contents")
    category = actual.split("/", 1)[0]
    category = {"image": "photo", "video": "video", "audio": "audio"}[category]
    return ValidatedUpload(filename, actual, category, file_size)
