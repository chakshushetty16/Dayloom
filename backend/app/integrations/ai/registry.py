"""Configuration-driven AI provider registry with no silent paid fallback."""

from app.core.config import Settings
from app.integrations.ai.base import (
    AIConsentRequiredError,
    AIProvider,
    AIProviderNotConfigured,
)
from app.integrations.ai.providers.gemini_provider import GeminiProvider
from app.integrations.ai.providers.local_provider import OllamaProvider
from app.integrations.ai.providers.openai_provider import OpenAIProvider

SUPPORTED_PROVIDERS = ("ollama", "openai", "gemini")


def get_ai_provider(settings: Settings) -> AIProvider:
    """Build the explicitly configured AI provider. Never silently falls back."""
    provider_name = (settings.ai_provider or "").strip().lower()
    if not provider_name:
        raise AIProviderNotConfigured()

    api_key = settings.ai_api_key.get_secret_value() if settings.ai_api_key else ""
    model = (settings.ai_model or "").strip()

    if provider_name == "ollama":
        return OllamaProvider(
            model=model,
            base_url=settings.ai_base_url or "http://localhost:11434",
            timeout_seconds=settings.ai_timeout_seconds,
        )
    if provider_name == "openai":
        base_url = settings.ai_base_url
        if not base_url or base_url.rstrip("/") == "http://localhost:11434":
            base_url = "https://api.openai.com/v1"
        return OpenAIProvider(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout_seconds=settings.ai_timeout_seconds,
        )
    if provider_name == "gemini":
        base_url = settings.ai_base_url
        if not base_url or base_url.rstrip("/") == "http://localhost:11434":
            base_url = "https://generativelanguage.googleapis.com/v1beta"
        return GeminiProvider(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout_seconds=settings.ai_timeout_seconds,
        )

    raise AIProviderNotConfigured(
        f"Unsupported AI_PROVIDER '{provider_name}'. "
        f"Choose one of: {', '.join(SUPPORTED_PROVIDERS)}."
    )


def ensure_external_consent(
    provider: AIProvider, settings: Settings, *, external_processing_consent: bool
) -> None:
    """Block sending personal memories to external providers without explicit consent."""
    if provider.is_external and settings.ai_external_consent_required:
        if not external_processing_consent:
            raise AIConsentRequiredError(
                f"Provider '{provider.name}' processes memories externally. "
                "Please confirm consent before generating."
            )
