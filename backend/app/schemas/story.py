"""Editable story contract schemas."""

from typing import Any

from pydantic import BaseModel


class StoryContent(BaseModel):
    blocks: list[dict[str, Any]]
