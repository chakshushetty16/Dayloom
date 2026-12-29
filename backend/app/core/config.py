"""Validated environment-backed application settings."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Dayloom"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    secret_key: SecretStr | None = None
    database_url: SecretStr | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    google_redirect_uri: str | None = None
    google_drive_redirect_uri: str | None = None
    google_drive_scopes: str = "https://www.googleapis.com/auth/drive.file"
    google_token_encryption_key: SecretStr | None = None
    drive_credentials_encryption_key: SecretStr | None = None
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"
    access_token_expire_minutes: int = Field(default=15, gt=0, le=60)
    refresh_token_expire_days: int = Field(default=30, gt=0, le=365)
    redis_url: SecretStr | None = None
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    log_level: str = "INFO"
    max_upload_size_mb: int = Field(default=50, gt=0, le=4096)
    allowed_media_types: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "image/jpeg",
            "image/png",
            "image/webp",
            "image/heic",
            "video/mp4",
            "video/quicktime",
            "audio/mpeg",
            "audio/wav",
            "audio/mp4",
        ]
    )
    auth_rate_limit_per_minute: int = Field(default=10, gt=0, le=1000)
    # Phase 4 AI / Story generation configuration (all optional; app starts without AI or Redis).
    ai_provider: str = ""
    ai_model: str = ""
    ai_base_url: str = "http://localhost:11434"
    ai_api_key: SecretStr | None = None
    ai_timeout_seconds: float = Field(default=90.0, gt=0, le=600)
    ai_max_context_chars: int = Field(default=16000, ge=1000, le=200000)
    ai_max_retries: int = Field(default=2, ge=0, le=5)
    ai_rate_limit_per_minute: int = Field(default=10, gt=0, le=1000)
    ai_external_consent_required: bool = True
    story_job_execution_mode: Literal["inline", "celery", "manual"] = "inline"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: str | list[str]) -> str | list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("allowed_media_types", mode="before")
    @classmethod
    def parse_allowed_media_types(cls, value: str | list[str]) -> str | list[str]:
        if isinstance(value, str):
            return [mime.strip().lower() for mime in value.split(",") if mime.strip()]
        return [mime.lower() for mime in value]

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError("API prefix must start with / and must not end with /")
        return value

    @property
    def database_url_value(self) -> str | None:
        return self.database_url.get_secret_value() if self.database_url else None

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
