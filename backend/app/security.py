from datetime import datetime
import secrets
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import get_settings


JWT_ISSUER = "portfolio-api"
JWT_AUDIENCE = "portfolio-admin"
JWT_ALGORITHM = "HS256"

_password_hasher = PasswordHasher()
DUMMY_PASSWORD_HASH = _password_hasher.hash(secrets.token_urlsafe(32))


class AuthConfigurationError(RuntimeError):
    pass


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        return False


def get_jwt_secret() -> str:
    configured_secret = get_settings().admin_jwt_secret
    if configured_secret is None:
        raise AuthConfigurationError("ADMIN_JWT_SECRET is not configured.")
    secret = configured_secret.get_secret_value()
    if len(secret) < 32:
        raise AuthConfigurationError("ADMIN_JWT_SECRET must contain at least 32 characters.")
    return secret


def create_admin_token(
    *,
    admin_id: int,
    session_id: str,
    csrf_token: str,
    issued_at: datetime,
    expires_at: datetime,
) -> str:
    return jwt.encode(
        {
            "sub": str(admin_id),
            "jti": session_id,
            "csrf": csrf_token,
            "iat": issued_at,
            "exp": expires_at,
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
        },
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def decode_admin_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[JWT_ALGORITHM],
        audience=JWT_AUDIENCE,
        issuer=JWT_ISSUER,
        options={
            "require": ["sub", "jti", "csrf", "iat", "exp", "iss", "aud"],
        },
    )
