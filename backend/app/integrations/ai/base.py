"""Provider-neutral AI task interface, result types, and sanitized error hierarchy."""

from dataclasses import dataclass, field
from typing import Any, Protocol


class AIProviderError(RuntimeError):
    """Base error for provider failures with messages safe for API responses."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.retryable = retryable


class AIProviderNotConfigured(AIProviderError):
    """Raised when no AI provider or required setting is configured."""

    def __init__(
        self,
        message: str = (
            "No AI provider is configured. Set AI_PROVIDER (for example 'ollama') "
            "and AI_MODEL in your backend environment."
        ),
    ) -> None:
        super().__init__(message, retryable=False)


class AIProviderTimeout(AIProviderError):
    """Raised when a provider call exceeds the configured timeout."""

    def __init__(self, message: str = "AI provider request timed out.") -> None:
        super().__init__(message, retryable=True)


class AIInvalidOutputError(AIProviderError):
    """Raised when a provider returns malformed or non-conforming structured output."""

    def __init__(self, message: str = "AI provider returned invalid structured output.") -> None:
        super().__init__(message, retryable=True)


class AIConsentRequiredError(AIProviderError):
    """Raised before sending personal memory data to an external AI provider without consent."""

    def __init__(
        self,
        message: str = (
            "Explicit consent is required before sending personal memory data to an "
            "external AI provider."
        ),
    ) -> None:
        super().__init__(message, retryable=False)


@dataclass(frozen=True)
class AIGenerationResult:
    provider: str
    model: str
    text: str
    data: dict[str, Any] | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    duration_ms: int | None = None


@dataclass(frozen=True)
class AIHealthStatus:
    provider: str
    model: str
    configured: bool
    healthy: bool
    is_external: bool
    detail: str | None = None


class AIProvider(Protocol):
    name: str
    model: str
    is_external: bool

    async def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> AIGenerationResult: ...

    async def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: dict[str, Any],
        temperature: float = 0.3,
    ) -> AIGenerationResult: ...

    async def health_check(self) -> AIHealthStatus: ...
