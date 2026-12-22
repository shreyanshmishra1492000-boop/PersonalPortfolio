from datetime import datetime, timedelta, timezone
import secrets

from sqlalchemy import select

from app.config import get_settings
from app.models.admin_user import AdminUser
from app.models.admin_session import AdminSession
from app.security import create_admin_token


def _login(client, email, password):
    return client.post(
        "/api/v1/admin/auth/login",
        json={"email": email, "password": password},
    )


def test_admin_login_sets_http_only_cookie_and_csrf_token(client, admin_credentials):
    email, password = admin_credentials

    response = _login(client, email, password)

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert len(response.json()["csrf_token"]) >= 32
    cookie_header = response.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "samesite=lax" in cookie_header
    assert "portfolio_admin_session=" in cookie_header
    assert "token" not in response.json()

    current = client.get("/api/v1/admin/auth/me")
    assert current.status_code == 200
    assert current.json()["csrf_token"] == response.json()["csrf_token"]
    assert current.headers["cache-control"] == "no-store"


def test_invalid_login_is_generic_and_rate_limited(client, admin_credentials):
    email, _ = admin_credentials
    payload = {"email": email, "password": secrets.token_urlsafe(16)}

    for _ in range(get_settings().admin_login_max_attempts):
        response = client.post("/api/v1/admin/auth/login", json=payload)
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."

    blocked = client.post("/api/v1/admin/auth/login", json=payload)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0


def test_missing_authentication_and_csrf_are_rejected(client, admin_credentials):
    email, password = admin_credentials
    assert client.get("/api/v1/admin/messages").status_code == 401
    assert client.post("/api/v1/admin/auth/login", json={
        "email": email,
        "password": password,
        "extra": "not allowed",
    }).status_code == 422

    response = _login(client, email, password)
    csrf_token = response.json()["csrf_token"]
    payload = {"is_read": True}

    missing = client.patch("/api/v1/admin/messages/1", json=payload)
    invalid = client.patch(
        "/api/v1/admin/messages/1",
        json=payload,
        headers={"X-CSRF-Token": "incorrect"},
    )
    assert missing.status_code == 403
    assert invalid.status_code == 403

    logout_without_csrf = client.post("/api/v1/admin/auth/logout")
    assert logout_without_csrf.status_code == 403
    valid_logout = client.post(
        "/api/v1/admin/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert valid_logout.status_code == 204
    assert client.get("/api/v1/admin/auth/me").status_code == 401


def test_expired_jwt_and_revoked_database_session_are_rejected(
    client,
    admin_credentials,
    db_session,
):
    email, password = admin_credentials
    settings = get_settings()
    admin = db_session.scalar(select(AdminUser).where(AdminUser.email == email))
    assert admin is not None
    now = datetime.now(timezone.utc)
    expired_token = create_admin_token(
        admin_id=admin.id,
        session_id=secrets.token_urlsafe(24),
        csrf_token=secrets.token_urlsafe(24),
        issued_at=now - timedelta(hours=2),
        expires_at=now - timedelta(hours=1),
    )
    client.cookies.set(
        settings.admin_cookie_name,
        expired_token,
        path=settings.admin_cookie_path,
    )
    expired_response = client.get("/api/v1/admin/auth/me")
    assert expired_response.status_code == 401
    assert expired_response.json()["detail"] == "Admin session expired."

    login_response = _login(client, email, password)
    assert login_response.status_code == 200
    admin_session = db_session.scalar(select(AdminSession))
    assert admin_session is not None
    admin_session.revoked_at = datetime.now(timezone.utc)
    db_session.commit()

    revoked_response = client.get("/api/v1/admin/auth/me")
    assert revoked_response.status_code == 401
