"""Provider-neutral AI task interface."""

from typing import Protocol


class AIProvider(Protocol):
    async def generate_structured_output(
        self, *, task: str, input_data: dict, schema: dict
    ) -> dict: ...
