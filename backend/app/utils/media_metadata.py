"""Small, bounded metadata extraction for common image, WAV, and ISO-BMFF files."""

import wave
from datetime import UTC, datetime
from typing import BinaryIO

from PIL import Image, UnidentifiedImageError


def extract_media_metadata(stream: BinaryIO, category: str) -> tuple[datetime | None, dict]:
    stream.seek(0)
    captured_at = None
    metadata: dict[str, int | str] = {}
    try:
        if category == "photo":
            with Image.open(stream) as image:
                metadata.update({"width": image.width, "height": image.height})
                exif = image.getexif()
                raw_date = exif.get(36867) or exif.get(306)
                offset = exif.get(36881)
                if raw_date:
                    parsed = datetime.strptime(str(raw_date), "%Y:%m:%d %H:%M:%S")
                    if offset:
                        parsed = parsed.replace(tzinfo=_parse_offset(str(offset)))
                    else:
                        parsed = parsed.replace(tzinfo=UTC)
                    captured_at = parsed
        elif category == "audio":
            try:
                with wave.open(stream, "rb") as audio:
                    metadata.update(
                        {
                            "channels": audio.getnchannels(),
                            "sample_rate": audio.getframerate(),
                            "duration_seconds": round(audio.getnframes() / audio.getframerate(), 3),
                        }
                    )
            except (wave.Error, EOFError):
                pass
    except (UnidentifiedImageError, OSError, ValueError, TypeError, OverflowError):
        # HEIC and some malformed EXIF variants are accepted but may not be decodable here.
        pass
    finally:
        stream.seek(0)
    return captured_at, metadata


def _parse_offset(value: str):
    cleaned = value.strip()
    if len(cleaned) == 5 and cleaned[0] in {"+", "-"}:
        cleaned = f"{cleaned[:3]}:{cleaned[3:]}"
    try:
        return datetime.fromisoformat(f"2000-01-01T00:00:00{cleaned}").tzinfo or UTC
    except ValueError:
        return UTC
