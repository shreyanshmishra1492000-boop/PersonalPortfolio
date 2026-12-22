from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/portfolio"
    test_database_url: str | None = None
    cors_origins: str = "http://localhost:4173,http://127.0.0.1:4173"
    admin_jwt_secret: SecretStr | None = None
    admin_jwt_ttl_minutes: int = Field(default=15, ge=5, le=60)
    admin_cookie_secure: bool = False
    admin_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    admin_login_max_attempts: int = Field(default=5, ge=3, le=20)
    admin_login_window_minutes: int = Field(default=15, ge=1, le=60)
    admin_login_lockout_minutes: int = Field(default=15, ge=1, le=240)
    openai_api_key: SecretStr | None = None
    assistant_model: str = Field(default="gpt-4o-mini", min_length=1, max_length=120)
    assistant_max_input_chars: int = Field(default=2000, ge=100, le=5000)
    assistant_max_context_chars: int = Field(default=24_000, ge=1000, le=100_000)
    assistant_max_output_tokens: int = Field(default=350, ge=50, le=2000)
    assistant_request_timeout_seconds: int = Field(default=20, ge=1, le=120)
    assistant_rate_limit_requests: int = Field(default=5, ge=1, le=100)
    assistant_rate_limit_window_minutes: int = Field(default=10, ge=1, le=60)
    assistant_daily_request_budget: int = Field(default=100, ge=1, le=100_000)

    @field_validator("admin_jwt_secret", mode="before")
    @classmethod
    def empty_jwt_secret_is_unset(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("admin_jwt_secret")
    @classmethod
    def require_long_jwt_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < 32:
            raise ValueError("ADMIN_JWT_SECRET must contain at least 32 characters.")
        return value

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def empty_openai_key_is_unset(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def validate_cookie_settings(self) -> "Settings":
        if self.admin_cookie_samesite == "none" and not self.admin_cookie_secure:
            raise ValueError("ADMIN_COOKIE_SECURE must be true when SameSite is none.")
        if self.app_env.lower() in {"production", "prod"} and not self.admin_cookie_secure:
            raise ValueError("ADMIN_COOKIE_SECURE must be true in production.")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def admin_cookie_name(self) -> str:
        return "portfolio_admin_session"

    @property
    def admin_cookie_path(self) -> str:
        return "/api/v1/admin"


@lru_cache
def get_settings() -> Settings:
    return Settings()
