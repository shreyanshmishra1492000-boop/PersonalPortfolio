import math
from typing import TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.contact_message import ContactMessage
from app.models.project import Project
from app.models.skill import Skill
from app.schemas.admin import (
    ContactMessageUpdate,
    ProjectAdminCreate,
    ProjectAdminUpdate,
    SkillAdminCreate,
    SkillAdminUpdate,
)


ModelType = TypeVar("ModelType")


def _commit(db: Session, item: ModelType) -> ModelType:
    try:
        db.add(item)
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise
    return item


def list_admin_projects(db: Session, page: int, page_size: int) -> tuple[list[Project], int, int]:
    total = db.scalar(select(func.count()).select_from(Project)) or 0
    total_pages = math.ceil(total / page_size) if total else 0
    items = list(
        db.scalars(
            select(Project)
            .order_by(Project.display_order.asc(), Project.name.asc(), Project.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return items, total, total_pages


def create_project(db: Session, payload: ProjectAdminCreate) -> Project:
    return _commit(db, Project(**payload.model_dump()))


def update_project(db: Session, project: Project, payload: ProjectAdminUpdate) -> Project:
    for field_name, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field_name, value)
    return _commit(db, project)


def list_admin_skills(db: Session, page: int, page_size: int) -> tuple[list[Skill], int, int]:
    total = db.scalar(select(func.count()).select_from(Skill)) or 0
    total_pages = math.ceil(total / page_size) if total else 0
    items = list(
        db.scalars(
            select(Skill)
            .order_by(Skill.category.asc(), Skill.display_order.asc(), Skill.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return items, total, total_pages


def list_content_categories(db: Session) -> list[str]:
    skill_categories = db.scalars(select(Skill.category).distinct()).all()
    project_category_lists = db.scalars(select(Project.categories)).all()
    categories = {
        value.strip()
        for value in [*skill_categories, *(category for values in project_category_lists for category in values)]
        if value.strip()
    }
    return sorted(categories, key=str.casefold)


def create_skill(db: Session, payload: SkillAdminCreate) -> Skill:
    return _commit(db, Skill(**payload.model_dump()))


def update_skill(db: Session, skill: Skill, payload: SkillAdminUpdate) -> Skill:
    for field_name, value in payload.model_dump(exclude_unset=True).items():
        setattr(skill, field_name, value)
    return _commit(db, skill)


def list_admin_messages(
    db: Session,
    page: int,
    page_size: int,
    is_read: bool | None,
) -> tuple[list[ContactMessage], int, int]:
    query = select(ContactMessage)
    count_query = select(func.count()).select_from(ContactMessage)
    if is_read is not None:
        query = query.where(ContactMessage.is_read.is_(is_read))
        count_query = count_query.where(ContactMessage.is_read.is_(is_read))

    total = db.scalar(count_query) or 0
    total_pages = math.ceil(total / page_size) if total else 0
    items = list(
        db.scalars(
            query.order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return items, total, total_pages


def update_contact_message(
    db: Session,
    message: ContactMessage,
    payload: ContactMessageUpdate,
) -> ContactMessage:
    message.is_read = payload.is_read
    return _commit(db, message)


def delete_contact_message(db: Session, message: ContactMessage) -> None:
    try:
        db.delete(message)
        db.commit()
    except Exception:
        db.rollback()
        raise


def dashboard_stats(db: Session) -> dict[str, int]:
    return {
        "total_projects": db.scalar(select(func.count()).select_from(Project)) or 0,
        "published_projects": db.scalar(
            select(func.count()).select_from(Project).where(Project.is_published.is_(True))
        ) or 0,
        "total_skills": db.scalar(select(func.count()).select_from(Skill)) or 0,
        "published_skills": db.scalar(
            select(func.count()).select_from(Skill).where(Skill.is_published.is_(True))
        ) or 0,
        "total_messages": db.scalar(select(func.count()).select_from(ContactMessage)) or 0,
        "unread_messages": db.scalar(
            select(func.count()).select_from(ContactMessage).where(ContactMessage.is_read.is_(False))
        ) or 0,
    }
