from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import math

from sqlalchemy import case, delete, update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.assistant_daily_usage import AssistantDailyUsage
from app.models.assistant_rate_limit import AssistantRateLimit


@dataclass(frozen=True)
class UsageDecision:
    allowed: bool
    detail: str | None = None
    retry_after: int | None = None
    usage_date: date | None = None


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _insert_for_dialect(db: Session, model: type[AssistantRateLimit] | type[AssistantDailyUsage]):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        return postgresql_insert(model)
    if dialect == "sqlite":
        return sqlite_insert(model)
    raise RuntimeError(f"Assistant usage tracking is not configured for database dialect {dialect}.")


def reserve_assistant_request(
    db: Session,
    client_host: str,
    api_key: str,
    settings: Settings,
    now: datetime | None = None,
) -> UsageDecision:
    now = now or datetime.now(timezone.utc)
    today: date = now.date()
    window = timedelta(minutes=settings.assistant_rate_limit_window_minutes)
    key_hash = hmac.new(
        api_key.encode("utf-8"),
        client_host.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    rate_limit_table = AssistantRateLimit.__table__
    expired_window = rate_limit_table.c.window_started_at <= now - window
    db.execute(
        delete(AssistantRateLimit).where(
            AssistantRateLimit.window_started_at < now - timedelta(days=1)
        )
    )
    rate_limit_insert = _insert_for_dialect(db, AssistantRateLimit).values(
        key_hash=key_hash,
        window_started_at=now,
        request_count=1,
    )
    rate_limit_statement = rate_limit_insert.on_conflict_do_update(
        index_elements=[rate_limit_table.c.key_hash],
        set_={
            "window_started_at": case(
                (expired_window, now),
                else_=rate_limit_table.c.window_started_at,
            ),
            "request_count": case(
                (expired_window, 1),
                else_=rate_limit_table.c.request_count + 1,
            ),
        },
    ).returning(
        rate_limit_table.c.request_count,
        rate_limit_table.c.window_started_at,
    )
    request_count, window_started_at = db.execute(rate_limit_statement).one()

    if request_count > settings.assistant_rate_limit_requests:
        db.commit()
        expires_at = _as_utc(window_started_at) + window
        retry_after = max(1, math.ceil((expires_at - now).total_seconds()))
        return UsageDecision(
            allowed=False,
            detail="You have reached the assistant request limit. Please wait before trying again.",
            retry_after=retry_after,
        )

    db.execute(
        delete(AssistantDailyUsage).where(AssistantDailyUsage.usage_date < today)
    )
    daily_table = AssistantDailyUsage.__table__
    daily_insert = _insert_for_dialect(db, AssistantDailyUsage).values(
        usage_date=today,
        request_count=0,
        prompt_tokens=0,
        completion_tokens=0,
    )
    db.execute(
        daily_insert.on_conflict_do_nothing(
            index_elements=[daily_table.c.usage_date]
        )
    )
    reserved_request = db.execute(
        update(AssistantDailyUsage)
        .where(
            AssistantDailyUsage.usage_date == today,
            AssistantDailyUsage.request_count < settings.assistant_daily_request_budget,
        )
        .values(request_count=AssistantDailyUsage.request_count + 1)
        .returning(AssistantDailyUsage.request_count)
    ).scalar_one_or_none()
    db.commit()

    if reserved_request is None:
        tomorrow = datetime.combine(today + timedelta(days=1), datetime.min.time(), timezone.utc)
        retry_after = max(1, math.ceil((tomorrow - now).total_seconds()))
        return UsageDecision(
            allowed=False,
            detail="The assistant's daily usage budget has been reached.",
            retry_after=retry_after,
        )
    return UsageDecision(allowed=True, usage_date=today)


def record_assistant_tokens(
    db: Session,
    usage_date: date,
    prompt_tokens: int,
    completion_tokens: int,
) -> None:
    result = db.execute(
        update(AssistantDailyUsage)
        .where(AssistantDailyUsage.usage_date == usage_date)
        .values(
            prompt_tokens=AssistantDailyUsage.prompt_tokens + max(0, prompt_tokens),
            completion_tokens=AssistantDailyUsage.completion_tokens + max(0, completion_tokens),
        )
    )
    if result.rowcount != 1:
        db.rollback()
        raise RuntimeError("Assistant usage reservation was not found.")
    db.commit()
