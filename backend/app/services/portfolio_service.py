import math

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import cast
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.skill import Skill


def paginated_projects(
    db: Session,
    page: int,
    page_size: int,
    category: str | None,
) -> tuple[list[Project], int, int]:
    query = select(Project).where(Project.is_published.is_(True))
    count_query = select(func.count()).select_from(Project).where(Project.is_published.is_(True))

    if category:
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            category_match = func.jsonb_exists(cast(Project.categories, JSONB), category).is_(True)
            query = query.where(category_match)
            count_query = count_query.where(category_match)
        else:
            published = list(db.scalars(query.order_by(Project.display_order.asc(), Project.name.asc())).all())
            published = [project for project in published if category in project.categories]
            total = len(published)
            total_pages = math.ceil(total / page_size) if total else 0
            start = (page - 1) * page_size
            return published[start:start + page_size], total, total_pages

    total = db.scalar(count_query) or 0
    total_pages = math.ceil(total / page_size) if total else 0
    items = list(
        db.scalars(
            query.order_by(Project.display_order.asc(), Project.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return items, total, total_pages


def get_project_by_slug(db: Session, slug: str) -> Project | None:
    return db.scalar(
        select(Project).where(Project.slug == slug, Project.is_published.is_(True))
    )


def paginated_skills(
    db: Session,
    page: int,
    page_size: int,
    category: str | None,
) -> tuple[list[Skill], int, int]:
    query = select(Skill).where(Skill.is_published.is_(True))
    count_query = select(func.count()).select_from(Skill).where(Skill.is_published.is_(True))

    if category:
        query = query.where(Skill.category == category)
        count_query = count_query.where(Skill.category == category)

    total = db.scalar(count_query) or 0
    total_pages = math.ceil(total / page_size) if total else 0
    items = list(
        db.scalars(
            query.order_by(Skill.display_order.asc(), Skill.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return items, total, total_pages
