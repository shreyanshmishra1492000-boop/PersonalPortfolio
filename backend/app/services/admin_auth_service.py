from datetime import datetime, timedelta, timezone
import hashlib

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.admin_login_attempt import AdminLoginAttempt
from app.models.admin_user import AdminUser
from app.security import hash_password


def normalize_email(email: str) -> str:
    return validate_email(email.strip(), check_deliverability=False).normalized.casefold()


def validate_admin_email(email: str) -> str:
    try:
        return normalize_email(email)
    except EmailNotValidError as error:
        raise ValueError("Enter a valid email address.") from error


def create_admin_account(db: Session, email: str, password: str) -> AdminUser:
    normalized_email = validate_admin_email(email)
    if not 12 <= len(password) <= 128:
        raise ValueError("Password must contain between 12 and 128 characters.")
    if db.scalar(select(AdminUser.id).limit(1)) is not None:
        raise ValueError("An admin account already exists.")

    account = AdminUser(email=normalized_email, password_hash=hash_password(password))
    db.add(account)
    try:
        db.commit()
        db.refresh(account)
    except IntegrityError as error:
        db.rollback()
        raise ValueError("An admin account with that email already exists.") from error
    return account


def login_bucket_hashes(email: str, client_host: str) -> list[str]:
    values = (f"email:{email.casefold()}", f"ip:{client_host}")
    return sorted(
        hashlib.sha256(value.encode("utf-8")).hexdigest()
        for value in values
    )


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _attempt_rows(db: Session, key_hashes: list[str]) -> list[AdminLoginAttempt]:
    return list(
        db.scalars(
            select(AdminLoginAttempt)
            .where(AdminLoginAttempt.key_hash.in_(key_hashes))
            .order_by(AdminLoginAttempt.key_hash)
            .with_for_update()
        ).all()
    )


def get_login_retry_after(
    db: Session,
    key_hashes: list[str],
    now: datetime,
) -> int | None:
    retry_after = 0
    changed = False
    window = timedelta(minutes=get_settings().admin_login_window_minutes)

    for row in _attempt_rows(db, key_hashes):
        blocked_until = _as_utc(row.blocked_until) if row.blocked_until else None
        if blocked_until is not None and blocked_until > now:
            retry_after = max(retry_after, int((blocked_until - now).total_seconds() + 0.999))
            continue

        window_started_at = _as_utc(row.window_started_at)
        if blocked_until is not None or now - window_started_at >= window:
            row.window_started_at = now
            row.failure_count = 0
            row.blocked_until = None
            changed = True

    if changed:
        db.commit()
    return retry_after or None


def record_failed_login(
    db: Session,
    key_hashes: list[str],
    now: datetime,
) -> None:
    dialect = db.get_bind().dialect.name
    values = [
        {
            "key_hash": key_hash,
            "window_started_at": now,
            "failure_count": 0,
            "blocked_until": None,
        }
        for key_hash in key_hashes
    ]
    if dialect == "postgresql":
        statement = postgresql_insert(AdminLoginAttempt).values(values)
    elif dialect == "sqlite":
        statement = sqlite_insert(AdminLoginAttempt).values(values)
    else:
        raise RuntimeError(f"Login throttling is not configured for database dialect {dialect}.")

    db.execute(statement.on_conflict_do_nothing(index_elements=["key_hash"]))
    window = timedelta(minutes=get_settings().admin_login_window_minutes)
    lockout = timedelta(minutes=get_settings().admin_login_lockout_minutes)
    max_attempts = get_settings().admin_login_max_attempts

    for row in _attempt_rows(db, key_hashes):
        window_started_at = _as_utc(row.window_started_at)
        blocked_until = _as_utc(row.blocked_until) if row.blocked_until else None
        if now - window_started_at >= window or (
            blocked_until is not None and blocked_until <= now
        ):
            row.window_started_at = now
            row.failure_count = 0
            row.blocked_until = None
        row.failure_count += 1
        if row.failure_count >= max_attempts:
            row.blocked_until = now + lockout

    db.execute(
        delete(AdminLoginAttempt).where(
            AdminLoginAttempt.window_started_at < now - timedelta(days=1),
            (AdminLoginAttempt.blocked_until.is_(None))
            | (AdminLoginAttempt.blocked_until < now),
        ).execution_options(synchronize_session=False)
    )
    db.commit()


def clear_login_attempts(db: Session, key_hashes: list[str]) -> None:
    db.execute(
        delete(AdminLoginAttempt).where(AdminLoginAttempt.key_hash.in_(key_hashes))
    )
