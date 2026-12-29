"""Google Gemini REST API provider implementation."""

import time
from typing import Any

import httpx

from app.integrations.ai.base import (
    AIGenerationResult,
    AIHealthStatus,
    AIProviderError,
    AIProviderNotConfigured,
    AIProviderTimeout,
)
from app.integrations.ai.providers._json import parse_json_object


class GeminiProvider:
    name = "gemini"
    is_external = True

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 90.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not model or not model.strip():
            raise AIProviderNotConfigured("AI_MODEL is required when AI_PROVIDER=gemini.")
        if not api_key or not api_key.strip():
            raise AIProviderNotConfigured("AI_API_KEY is required when AI_PROVIDER=gemini.")
        self.model = model.strip()
        self._api_key = api_key.strip()
        self.base_url = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._client = client

    async def _post_generate(self, payload: dict[str, Any]) -> tuple[dict[str, Any], int]:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        started = time.perf_counter()
        try:
            if self._client is not None:
                response = await self._client.post(
                    url, headers=headers, json=payload, timeout=self.timeout_seconds
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise AIProviderTimeout("Gemini provider request timed out.") from exc
        except httpx.RequestError as exc:
            raise AIProviderError(
                "Could not reach the configured Gemini provider.", retryable=True
            ) from exc

        duration_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code == 429 or response.status_code >= 500:
            raise AIProviderError(
                f"Gemini returned temporary error (HTTP {response.status_code}).", retryable=True
            )
        if response.status_code >= 400:
            raise AIProviderError(
                f"Gemini rejected the request (HTTP {response.status_code}).", retryable=False
            )
        try:
            return response.json(), duration_ms
        except ValueError as exc:
            raise AIProviderError("Gemini returned an unreadable response.", retryable=True) from exc

    @staticmethod
    def _extract_text(body: dict[str, Any]) -> str:
        candidates = body.get("candidates") or []
        if not candidates:
            return ""
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        return "".join(part.get("text", "") for part in parts if isinstance(part, dict)).strip()

    async def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> AIGenerationResult:
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        body, duration_ms = await self._post_generate(payload)
        text = self._extract_text(body)
        usage = body.get("usageMetadata") or {}
        return AIGenerationResult(
            provider=self.name,
            model=self.model,
            text=text,
            usage=dict(usage),
            duration_ms=duration_ms,
        )

    async def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: dict[str, Any],
        temperature: float = 0.3,
    ) -> AIGenerationResult:
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        body, duration_ms = await self._post_generate(payload)
        text = self._extract_text(body)
        parsed = parse_json_object(text)
        usage = body.get("usageMetadata") or {}
        return AIGenerationResult(
            provider=self.name,
            model=self.model,
            text=text,
            data=parsed,
            usage=dict(usage),
            duration_ms=duration_ms,
        )

    async def health_check(self) -> AIHealthStatus:
        return AIHealthStatus(
            provider=self.name,
            model=self.model,
            configured=True,
            healthy=True,
            is_external=self.is_external,
            detail="Configured (external connectivity is not probed automatically).",
        )
