from dataclasses import dataclass
from datetime import datetime, timezone
import secrets

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.admin_session import AdminSession
from app.models.admin_user import AdminUser
from app.security import AuthConfigurationError, decode_admin_token


@dataclass(frozen=True)
class AdminPrincipal:
    user: AdminUser
    session: AdminSession
    csrf_token: str


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def get_current_admin(
    request: Request,
    db: Session = Depends(get_db),
) -> AdminPrincipal:
    settings = get_settings()
    token = request.cookies.get(settings.admin_cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required.",
        )

    try:
        claims = decode_admin_token(token)
    except AuthConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin authentication is not configured.",
        ) from error
    except jwt.ExpiredSignatureError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session expired.",
        ) from error
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session is invalid.",
        ) from error

    subject = claims.get("sub")
    session_id = claims.get("jti")
    csrf_token = claims.get("csrf")
    if (
        not isinstance(subject, str)
        or not subject.isdigit()
        or not isinstance(session_id, str)
        or not isinstance(csrf_token, str)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session is invalid.",
        )

    admin_session = db.scalar(
        select(AdminSession).where(AdminSession.jti == session_id)
    )
    admin = db.get(AdminUser, int(subject))
    now = datetime.now(timezone.utc)
    if (
        admin_session is None
        or admin is None
        or not admin.is_active
        or admin_session.admin_user_id != admin.id
        or admin_session.revoked_at is not None
        or _as_utc(admin_session.expires_at) <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session is no longer active.",
        )

    return AdminPrincipal(user=admin, session=admin_session, csrf_token=csrf_token)


def require_csrf(
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    principal: AdminPrincipal = Depends(get_current_admin),
) -> AdminPrincipal:
    if (
        csrf_token is None
        or len(csrf_token) > 256
        or not secrets.compare_digest(principal.csrf_token, csrf_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed.",
        )
    return principal
