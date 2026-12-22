from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.schemas.contact import ContactCreate, ContactCreated
from app.services.contact_rate_limit_service import reserve_contact_submission
from app.services.contact_service import create_contact_message

router = APIRouter(prefix="/contact", tags=["contact"])


@router.post("", response_model=ContactCreated, status_code=status.HTTP_201_CREATED)
def submit_contact(
    payload: ContactCreate,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ContactCreated:
    client_host = request.client.host if request.client else "unknown"
    decision = reserve_contact_submission(db, client_host, settings)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many contact submissions. Please try again later.",
            headers={"Retry-After": str(decision.retry_after or 1)},
        )
    message = create_contact_message(db, payload)
    return ContactCreated(id=message.id)
