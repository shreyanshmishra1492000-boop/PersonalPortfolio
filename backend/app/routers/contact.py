from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.contact import ContactCreate, ContactCreated
from app.services.contact_service import create_contact_message

router = APIRouter(prefix="/contact", tags=["contact"])


@router.post("", response_model=ContactCreated, status_code=status.HTTP_201_CREATED)
def submit_contact(payload: ContactCreate, db: Session = Depends(get_db)) -> ContactCreated:
    message = create_contact_message(db, payload)
    return ContactCreated(id=message.id)
