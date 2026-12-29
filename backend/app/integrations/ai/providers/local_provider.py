"""Local/self-hosted Ollama provider implementation."""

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


class OllamaProvider:
    name = "ollama"
    is_external = False

    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://localhost:11434",
        timeout_seconds: float = 90.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not model or not model.strip():
            raise AIProviderNotConfigured(
                "AI_MODEL is required when AI_PROVIDER=ollama. "
                "Set AI_MODEL to an installed Ollama model name."
            )
        self.model = model.strip()
        self.base_url = (base_url or "http://localhost:11434").rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._client = client

    async def _post_chat(self, payload: dict[str, Any]) -> tuple[dict[str, Any], int]:
        url = f"{self.base_url}/api/chat"
        started = time.perf_counter()
        try:
            if self._client is not None:
                response = await self._client.post(url, json=payload, timeout=self.timeout_seconds)
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise AIProviderTimeout("Ollama request timed out.") from exc
        except httpx.RequestError as exc:
            raise AIProviderError(
                "Could not reach the configured Ollama server.", retryable=True
            ) from exc

        duration_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 500:
            raise AIProviderError("Ollama returned a server error.", retryable=True)
        if response.status_code >= 400:
            raise AIProviderError(
                f"Ollama rejected the request (HTTP {response.status_code}).", retryable=False
            )
        try:
            return response.json(), duration_ms
        except ValueError as exc:
            raise AIProviderError("Ollama returned an unreadable response.", retryable=True) from exc

    async def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> AIGenerationResult:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature},
        }
        body, duration_ms = await self._post_chat(payload)
        text = ((body.get("message") or {}).get("content") or "").strip()
        usage = {
            "prompt_tokens": body.get("prompt_eval_count"),
            "completion_tokens": body.get("eval_count"),
        }
        return AIGenerationResult(
            provider=self.name,
            model=self.model,
            text=text,
            usage={k: v for k, v in usage.items() if v is not None},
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
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature},
        }
        body, duration_ms = await self._post_chat(payload)
        text = ((body.get("message") or {}).get("content") or "").strip()
        parsed = parse_json_object(text)
        usage = {
            "prompt_tokens": body.get("prompt_eval_count"),
            "completion_tokens": body.get("eval_count"),
        }
        return AIGenerationResult(
            provider=self.name,
            model=self.model,
            text=text,
            data=parsed,
            usage={k: v for k, v in usage.items() if v is not None},
            duration_ms=duration_ms,
        )

    async def health_check(self) -> AIHealthStatus:
        url = f"{self.base_url}/api/tags"
        try:
            if self._client is not None:
                response = await self._client.get(url, timeout=5.0)
            else:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get(url)
        except httpx.HTTPError:
            return AIHealthStatus(
                provider=self.name,
                model=self.model,
                configured=True,
                healthy=False,
                is_external=self.is_external,
                detail="Could not reach Ollama at the configured base URL.",
            )
        if response.status_code != 200:
            return AIHealthStatus(
                provider=self.name,
                model=self.model,
                configured=True,
                healthy=False,
                is_external=self.is_external,
                detail=f"Ollama returned HTTP {response.status_code}.",
            )
        try:
            models = [m.get("name", "") for m in response.json().get("models", [])]
        except ValueError:
            models = []
        has_model = any(name == self.model or name.startswith(f"{self.model}:") for name in models)
        return AIHealthStatus(
            provider=self.name,
            model=self.model,
            configured=True,
            healthy=has_model,
            is_external=self.is_external,
            detail=None if has_model else f"Configured model '{self.model}' is not pulled locally.",
        )
