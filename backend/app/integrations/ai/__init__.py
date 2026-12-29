"""Provider-independent AI integration layer."""

from app.integrations.ai.base import (
    AIConsentRequiredError,
    AIGenerationResult,
    AIHealthStatus,
    AIInvalidOutputError,
    AIProvider,
    AIProviderError,
    AIProviderNotConfigured,
    AIProviderTimeout,
)
from app.integrations.ai.registry import ensure_external_consent, get_ai_provider

__all__ = [
    "AIConsentRequiredError",
    "AIGenerationResult",
    "AIHealthStatus",
    "AIInvalidOutputError",
    "AIProvider",
    "AIProviderError",
    "AIProviderNotConfigured",
    "AIProviderTimeout",
    "ensure_external_consent",
    "get_ai_provider",
]
