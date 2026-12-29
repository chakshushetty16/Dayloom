"""Shared safe JSON extraction helper for AI providers."""

import json
import re
from typing import Any

from app.integrations.ai.base import AIInvalidOutputError

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL | re.IGNORECASE)


def parse_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object returned by a language model, stripping optional code fences."""
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise AIInvalidOutputError("AI provider returned an empty response.")

    fence_match = _CODE_FENCE_RE.match(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            raise AIInvalidOutputError("AI provider did not return valid JSON.") from None
        try:
            parsed = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise AIInvalidOutputError("AI provider returned malformed JSON.") from exc

    if not isinstance(parsed, dict):
        raise AIInvalidOutputError("AI provider JSON response must be an object.")
    return parsed
