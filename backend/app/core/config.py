from functools import lru_cache
from typing import List, Optional

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # --- Application ---
    APP_NAME: str = "CyberWissen CIAM Onboarding API"
    APP_ENV: str = "development"  # development | staging | production
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # --- Secrets ---
    # SECRET_KEY signs onboarding session tokens and derives the PII encryption
    # key. It MUST be overridden in any non-development environment.
    SECRET_KEY: str = "dev-only-insecure-secret-change-me"
    # Admin API key gates operational/admin endpoints (listing, audit).
    ADMIN_API_KEY: str = "dev-only-insecure-admin-key-change-me"

    # --- Persistence ---
    # Async SQLAlchemy URL. Defaults to a local SQLite file; swap for
    # postgresql+asyncpg://... in production without code changes.
    DATABASE_URL: str = "sqlite+aiosqlite:///./ciam_onboarding.db"
    DB_ECHO: bool = False

    # --- Security / sessions ---
    SESSION_TTL_SECONDS: int = 60 * 60  # onboarding session token lifetime (1h)
    MAX_REQUEST_BODY_BYTES: int = 64 * 1024  # 64 KB ceiling for JSON bodies

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # --- Rate limiting (in-process, fixed window) ---
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100  # requests per window per client
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_START_REQUESTS: int = 10  # stricter limit for POST /start

    # --- Docs ---
    # When None, docs are auto-enabled only outside production.
    ENABLE_DOCS: Optional[bool] = None

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"

    @property
    def docs_enabled(self) -> bool:
        if self.ENABLE_DOCS is not None:
            return self.ENABLE_DOCS
        return not self.is_production

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @field_validator("APP_ENV")
    @classmethod
    def _normalize_env(cls, value: str) -> str:
        normalized = value.lower()
        allowed = {"development", "staging", "production", "test"}
        if normalized not in allowed:
            raise ValueError(f"APP_ENV must be one of {sorted(allowed)}")
        return normalized

    @model_validator(mode="after")
    def _enforce_production_secrets(self) -> "Settings":
        """Refuse to boot in production with insecure defaults."""
        if self.is_production:
            insecure = {
                "SECRET_KEY": "dev-only-insecure-secret-change-me",
                "ADMIN_API_KEY": "dev-only-insecure-admin-key-change-me",
            }
            for name, default in insecure.items():
                value = getattr(self, name)
                if value == default or len(value) < 32:
                    raise ValueError(
                        f"{name} must be set to a strong value (>=32 chars) in production"
                    )
            if "*" in self.cors_origins_list:
                raise ValueError("CORS_ORIGINS must not be '*' in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
