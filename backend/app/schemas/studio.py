"""Template Studio contract schemas."""

from typing import Any

from pydantic import BaseModel


class DesignContent(BaseModel):
    elements: list[dict[str, Any]]
