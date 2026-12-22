import pytest
from pydantic import ValidationError

from app.config import Settings


PRODUCTION_SETTINGS = {
    "app_env": "production",
    "database_url": "postgresql+psycopg://app:secret@db.example.test/portfolio",
    "cors_origins": "https://portfolio.example.test",
    "admin_cookie_secure": True,
    "admin_jwt_secret": "test-production-secret-that-is-at-least-32-characters",
}


def test_production_settings_require_database_and_https_origins():
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(
            _env_file=None,
            app_env="production",
            admin_cookie_secure=True,
            admin_jwt_secret=PRODUCTION_SETTINGS["admin_jwt_secret"],
            cors_origins=PRODUCTION_SETTINGS["cors_origins"],
        )

    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        Settings(
            _env_file=None,
            **{
                **PRODUCTION_SETTINGS,
                "cors_origins": "http://localhost:4173",
            },
        )


def test_production_settings_require_a_jwt_secret():
    values = {**PRODUCTION_SETTINGS, "admin_jwt_secret": None}

    with pytest.raises(ValidationError, match="ADMIN_JWT_SECRET"):
        Settings(_env_file=None, **values)


def test_valid_production_settings_are_accepted():
    settings = Settings(_env_file=None, **PRODUCTION_SETTINGS)

    assert settings.allowed_origins == ["https://portfolio.example.test"]
