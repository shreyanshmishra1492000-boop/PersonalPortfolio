from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"

    # Database configuration
    database_url: str = "sqlite:///./portfolio.db"
    test_database_url: str | None = None

    # CORS configuration
    cors_origins: str = (
        "http://localhost:4173,"
        "http://127.0.0.1:4173,"
        "http://localhost:5500,"
        "http://127.0.0.1:5500"
    )

    # Admin authentication
    admin_jwt_secret: SecretStr | None = None
    admin_jwt_ttl_minutes: int = Field(default=15, ge=5, le=60)
    admin_cookie_secure: bool = False
    admin_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    admin_login_max_attempts: int = Field(default=5, ge=3, le=20)
    admin_login_window_minutes: int = Field(default=15, ge=1, le=60)
    admin_login_lockout_minutes: int = Field(default=15, ge=1, le=240)

    # AI assistant provider configuration
    assistant_provider: Literal["openai", "groq"] = "groq"

    openai_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None

    groq_base_url: str = "https://api.groq.com/openai/v1"

    assistant_model: str = Field(
        default="llama-3.3-70b-versatile",
        min_length=1,
        max_length=120,
    )

    assistant_max_input_chars: int = Field(
        default=2000, ge=100, le=5000
    )

    assistant_max_context_chars: int = Field(
        default=24_000, ge=1000, le=100_000
    )

    assistant_max_output_tokens: int = Field(
        default=350, ge=50, le=2000
    )

    assistant_request_timeout_seconds: int = Field(
        default=20, ge=1, le=120
    )

    assistant_rate_limit_requests: int = Field(
        default=5, ge=1, le=100
    )

    assistant_rate_limit_window_minutes: int = Field(
        default=10, ge=1, le=60
    )

    assistant_daily_request_budget: int = Field(
        default=100, ge=1, le=100_000
    )

    # Contact form configuration
    contact_rate_limit_requests: int = Field(
        default=5, ge=1, le=100
    )

    contact_rate_limit_window_minutes: int = Field(
        default=15, ge=1, le=240
    )

    # Admin JWT validation
    @field_validator("admin_jwt_secret", mode="before")
    @classmethod
    def empty_jwt_secret_is_unset(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("admin_jwt_secret")
    @classmethod
    def require_long_jwt_secret(
        cls, value: SecretStr | None
    ) -> SecretStr | None:

        if value is not None and len(value.get_secret_value()) < 32:
            raise ValueError(
                "ADMIN_JWT_SECRET must contain at least 32 characters."
            )

        return value

    # OpenAI and Groq API key validation
    @field_validator(
        "openai_api_key",
        "groq_api_key",
        mode="before",
    )
    @classmethod
    def empty_api_key_is_unset(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None

        return value

    # Production runtime validation
    @model_validator(mode="after")
    def validate_runtime_settings(self) -> "Settings":

        if (
            self.admin_cookie_samesite == "none"
            and not self.admin_cookie_secure
        ):
            raise ValueError(
                "ADMIN_COOKIE_SECURE must be true when SameSite is none."
            )

        if self.app_env.lower() not in {"production", "prod"}:
            return self

        if not self.admin_cookie_secure:
            raise ValueError(
                "ADMIN_COOKIE_SECURE must be true in production."
            )

        if self.admin_jwt_secret is None:
            raise ValueError(
                "ADMIN_JWT_SECRET must be configured in production."
            )

        # Production database validation
        database = urlsplit(self.database_url)

        if database.scheme == "sqlite":

            if (
                not database.path
                or database.path in {"/", "/:memory:"}
                or database.query
            ):
                raise ValueError(
                    "Production SQLite must use a persistent database file."
                )

        elif database.scheme in {"postgresql", "postgresql+psycopg"}:

            if (
                not database.hostname
                or database.hostname.casefold()
                in {"localhost", "127.0.0.1", "::1"}
            ):
                raise ValueError(
                    "DATABASE_URL must point to a production PostgreSQL host."
                )

        else:
            raise ValueError("Unsupported database configuration.")

        # Production CORS validation
        origins = self.allowed_origins

        if not origins:
            raise ValueError(
                "CORS_ORIGINS must contain at least one production origin."
            )

        for origin in origins:
            parsed_origin = urlsplit(origin)

            if (
                parsed_origin.scheme != "https"
                or not parsed_origin.hostname
                or parsed_origin.hostname.casefold()
                in {"localhost", "127.0.0.1", "::1"}
                or parsed_origin.username is not None
                or parsed_origin.password is not None
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
            ):
                raise ValueError(
                    "CORS_ORIGINS must contain HTTPS origins "
                    "without paths or credentials in production."
                )

        return self

    # Select API key based on configured provider
    @property
    def assistant_api_key(self) -> SecretStr | None:

        if self.assistant_provider == "groq":
            return self.groq_api_key

        return self.openai_api_key

    # Select API base URL based on configured provider
    @property
    def assistant_base_url(self) -> str:

        if self.assistant_provider == "groq":
            return self.groq_base_url

        return "https://api.openai.com/v1"

    # Allowed frontend origins
    @property
    def allowed_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def admin_cookie_name(self) -> str:
        return "portfolio_admin_session"

    @property
    def admin_cookie_path(self) -> str:
        return "/api/v1/admin"


@lru_cache
def get_settings() -> Settings:
    return Settings()