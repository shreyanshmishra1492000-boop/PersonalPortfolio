from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import math

from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.contact_rate_limit import ContactRateLimit


@dataclass(frozen=True)
class ContactRateLimitDecision:
    allowed: bool
    retry_after: int | None = None


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def reserve_contact_submission(
    db: Session,
    client_host: str,
    settings: Settings,
    now: datetime | None = None,
) -> ContactRateLimitDecision:
    now = now or datetime.now(timezone.utc)
    window = timedelta(minutes=settings.contact_rate_limit_window_minutes)
    secret = (
        settings.admin_jwt_secret.get_secret_value()
        if settings.admin_jwt_secret is not None
        else "development-contact-rate-limit"
    )
    key_hash = hmac.new(
        secret.encode("utf-8"),
        f"contact:{client_host}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    db.execute(
        delete(ContactRateLimit).where(
            ContactRateLimit.window_started_at < now - timedelta(days=1)
        )
    )

    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        insert = postgresql_insert(ContactRateLimit)
    elif dialect == "sqlite":
        insert = sqlite_insert(ContactRateLimit)
    else:
        raise RuntimeError(
            f"Contact rate limiting is not configured for database dialect {dialect}."
        )

    table = ContactRateLimit.__table__
    expired_window = table.c.window_started_at <= now - window
    statement = insert.values(
        key_hash=key_hash,
        window_started_at=now,
        request_count=1,
    ).on_conflict_do_update(
        index_elements=[table.c.key_hash],
        set_={
            "window_started_at": case(
                (expired_window, now),
                else_=table.c.window_started_at,
            ),
            "request_count": case(
                (expired_window, 1),
                else_=table.c.request_count + 1,
            ),
        },
    ).returning(table.c.request_count, table.c.window_started_at)
    request_count, window_started_at = db.execute(statement).one()
    db.commit()

    if request_count <= settings.contact_rate_limit_requests:
        return ContactRateLimitDecision(allowed=True)

    expires_at = _as_utc(window_started_at) + window
    retry_after = max(1, math.ceil((expires_at - now).total_seconds()))
    return ContactRateLimitDecision(allowed=False, retry_after=retry_after)
