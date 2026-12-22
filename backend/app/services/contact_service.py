from sqlalchemy.orm import Session

from app.models.contact_message import ContactMessage


def create_contact_message(db: Session, payload) -> ContactMessage:
    message = ContactMessage(
        name=payload.name.strip(),
        email=str(payload.email).lower(),
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(message)
    try:
        db.commit()
        db.refresh(message)
        return message
    except Exception:
        db.rollback()
        raise
