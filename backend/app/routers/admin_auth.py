from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.admin_auth import AdminPrincipal, get_current_admin, require_csrf
from app.models.admin_session import AdminSession
from app.models.admin_user import AdminUser
from app.schemas.admin import AdminLogin, AdminSessionRead
from app.security import (
    DUMMY_PASSWORD_HASH,
    AuthConfigurationError,
    create_admin_token,
    get_jwt_secret,
    verify_password,
)
from app.services.admin_auth_service import (
    clear_login_attempts,
    get_login_retry_after,
    login_bucket_hashes,
    normalize_email,
    record_failed_login,
)


router = APIRouter(prefix="/admin/auth", tags=["admin authentication"])


def _set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.admin_cookie_name,
        value=token,
        max_age=settings.admin_jwt_ttl_minutes * 60,
        httponly=True,
        secure=settings.admin_cookie_secure,
        samesite=settings.admin_cookie_samesite,
        path=settings.admin_cookie_path,
    )


def _clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.admin_cookie_name,
        path=settings.admin_cookie_path,
        secure=settings.admin_cookie_secure,
        httponly=True,
        samesite=settings.admin_cookie_samesite,
    )


@router.post("/login", response_model=AdminSessionRead)
def login(
    payload: AdminLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AdminSessionRead:
    try:
        get_jwt_secret()
    except AuthConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin authentication is not configured.",
        ) from error

    email = normalize_email(str(payload.email))
    client_host = request.client.host if request.client else "unknown"
    bucket_hashes = login_bucket_hashes(email, client_host)
    now = datetime.now(timezone.utc)

    retry_after = get_login_retry_after(db, bucket_hashes, now)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many sign-in attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    admin = db.scalar(select(AdminUser).where(AdminUser.email == email))
    candidate_hash = admin.password_hash if admin is not None else DUMMY_PASSWORD_HASH
    password_matches = verify_password(payload.password, candidate_hash)
    if admin is None or not admin.is_active or not password_matches:
        record_failed_login(db, bucket_hashes, now)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    settings = get_settings()
    expires_at = now + timedelta(minutes=settings.admin_jwt_ttl_minutes)
    session_id = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    admin_session = AdminSession(
        jti=session_id,
        admin_user_id=admin.id,
        expires_at=expires_at,
    )
    db.add(admin_session)
    clear_login_attempts(db, bucket_hashes)
    db.commit()

    token = create_admin_token(
        admin_id=admin.id,
        session_id=session_id,
        csrf_token=csrf_token,
        issued_at=now,
        expires_at=expires_at,
    )
    _set_session_cookie(response, token)
    response.headers["Cache-Control"] = "no-store"
    return AdminSessionRead(email=admin.email, csrf_token=csrf_token)


@router.get("/me", response_model=AdminSessionRead)
def current_session(
    response: Response,
    principal: AdminPrincipal = Depends(get_current_admin),
) -> AdminSessionRead:
    response.headers["Cache-Control"] = "no-store"
    return AdminSessionRead(
        email=principal.user.email,
        csrf_token=principal.csrf_token,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    principal.session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    _clear_session_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
