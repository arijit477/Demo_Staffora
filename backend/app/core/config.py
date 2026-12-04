"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings for Staffora backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Staffora"
    app_version: str = "0.1.0"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_debug: bool = False
    api_v1_prefix: str = "/api/v1"

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "https://frontend-beta-mocha-8p0pvmygqx.vercel.app",
        ]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: list[str] | str | None) -> list[str]:
        """Accept JSON arrays, comma-separated strings, or a single origin URL."""
        if value is None:
            return ["http://localhost:5173"]
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned:
                return ["http://localhost:5173"]
            if cleaned.startswith("["):
                import json

                parsed = json.loads(cleaned)
                return [str(origin).strip().rstrip("/") for origin in parsed if str(origin).strip()]
            return [origin.strip().rstrip("/") for origin in cleaned.split(",") if origin.strip()]
        return [str(origin).strip().rstrip("/") for origin in value if str(origin).strip()]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _normalize_cors_origins(cls, value: object) -> object:
        """Accept JSON or comma-separated origins and strip trailing '/' or '/*'."""
        if isinstance(value, str):
            raw = value.strip()
            if raw.startswith("["):
                import json

                items: object = json.loads(raw)
            else:
                items = [part for part in raw.split(",") if part.strip()]
        elif isinstance(value, (list, tuple, set)):
            items = list(value)
        else:
            return value

        if not isinstance(items, list):
            return value

        cleaned: list[str] = []
        for item in items:
            origin = str(item).strip().rstrip("*")
            origin = origin.rstrip("/")
            if origin:
                cleaned.append(origin)
        return cleaned

    # Database (Neon Serverless PostgreSQL)
    database_url: str | None = None
    database_direct_url: str | None = None
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=10, ge=0, le=50)

    # Redis & Rate Limiting
    redis_url: str | None = None
    rate_limit_fail_closed_in_production: bool = True

    # Celery Background Workers
    celery_broker_url: str | None = None
    celery_result_backend: str | None = None
    celery_task_always_eager: bool = False

    # Private Document Storage (local for dev/tests, s3 for staging/production)
    storage_backend: Literal["local", "s3"] = "local"
    s3_bucket_name: str | None = None
    s3_region: str = "eu-west-2"
    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_presigned_ttl_seconds: int = Field(default=120, ge=30, le=900)

    # Authentication & Cookies
    jwt_secret_key: str = "dev-only-insecure-secret-change-me-32bytes"
    jwt_issuer: str = "staffora"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=120)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)

    access_cookie_name: str = "staffora_access"
    refresh_cookie_name: str = "staffora_refresh"
    csrf_cookie_name: str = "staffora_csrf"
    cookie_secure: bool | None = None
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    csrf_enabled: bool = True

    # Rate Limiting (separate login & registration windows)
    login_rate_limit_max_requests: int = Field(default=10, ge=1, le=1000)
    login_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    register_rate_limit_max_requests: int = Field(default=5, ge=1, le=1000)
    register_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    # Dev-only bootstrap secret (disabled in production)
    bootstrap_admin_secret: str | None = None

    # Frontend base URL for Stripe Checkout / Portal redirects & notification links
    app_base_url: str = "http://localhost:5173"

    # Stripe Billing (test or live secret via env only)
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_webhook_tolerance_seconds: int = Field(default=300, ge=30, le=3600)

    # Amazon SES Email Provider
    email_provider: Literal["mock", "logging", "ses"] = "mock"
    ses_region: str = "eu-west-2"
    ses_access_key_id: str | None = None
    ses_secret_access_key: str | None = None
    ses_from_email: str = "noreply@staffora.local"
    ses_from_name: str = "Staffora"
    ses_reply_to_email: str | None = None

    # Twilio SMS Provider
    sms_provider: Literal["mock", "logging", "twilio"] = "mock"
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_from_number: str | None = None
    twilio_status_callback_url: str | None = None

    @field_validator(
        "database_url",
        "database_direct_url",
        "redis_url",
        "celery_broker_url",
        "celery_result_backend",
        "s3_bucket_name",
        "s3_endpoint_url",
        "s3_access_key_id",
        "s3_secret_access_key",
        "stripe_secret_key",
        "stripe_webhook_secret",
        "ses_access_key_id",
        "ses_secret_access_key",
        "ses_reply_to_email",
        "twilio_account_sid",
        "twilio_auth_token",
        "twilio_from_number",
        "twilio_status_callback_url",
        mode="before",
    )
    @classmethod
    def _empty_or_placeholder_to_none(cls, value: str | None) -> str | None:
        """Treat empty strings or REPLACE_* placeholders as unconfigured."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned or "REPLACE_" in cleaned:
            return None
        return cleaned

    @model_validator(mode="after")
    def _validate_production_security(self) -> "Settings":
        base_origin = self.app_base_url.strip().rstrip("/")
        if base_origin.startswith(("http://", "https://")) and base_origin not in self.cors_origins:
            self.cors_origins.append(base_origin)
        if self.cookie_secure is None:
            self.cookie_secure = self.app_env == "production"
        if self.app_env == "production":
            if (
                not self.jwt_secret_key
                or "dev-only" in self.jwt_secret_key
                or "REPLACE_" in self.jwt_secret_key
                or len(self.jwt_secret_key) < 32
            ):
                raise ValueError("JWT_SECRET_KEY must be a strong >=32-char secret in production.")
            if self.bootstrap_admin_secret:
                raise ValueError("BOOTSTRAP_ADMIN_SECRET must be disabled in production.")
            if not self.redis_url:
                raise ValueError("REDIS_URL must be configured in production.")
            if self.storage_backend != "s3" or not self.s3_bucket_name:
                raise ValueError(
                    "STORAGE_BACKEND=s3 and S3_BUCKET_NAME are required in production."
                )
            if not self.stripe_secret_key or not self.stripe_webhook_secret:
                raise ValueError("Stripe production/test keys must be configured in production.")
            if self.email_provider in {"mock", "logging"}:
                raise ValueError("EMAIL_PROVIDER cannot be mock/logging in production.")
            if self.sms_provider in {"mock", "logging"}:
                raise ValueError("SMS_PROVIDER cannot be mock/logging in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
