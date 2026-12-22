from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.admin_auth import AdminPrincipal, get_current_admin, require_csrf
from app.models.contact_message import ContactMessage
from app.models.project import Project
from app.models.skill import Skill
from app.schemas.admin import (
    AdminDashboardStats,
    ContactMessageAdminRead,
    ContactMessageUpdate,
    ProjectAdminCreate,
    ProjectAdminRead,
    ProjectAdminUpdate,
    SkillAdminCreate,
    SkillAdminRead,
    SkillAdminUpdate,
    contact_message_admin_read,
    project_admin_read,
    skill_admin_read,
)
from app.schemas.common import PaginatedResponse
from app.services.admin_content_service import (
    create_project,
    create_skill,
    dashboard_stats,
    delete_contact_message,
    list_admin_messages,
    list_admin_projects,
    list_admin_skills,
    list_content_categories,
    update_contact_message,
    update_project,
    update_skill,
)


router = APIRouter(prefix="/admin", tags=["admin content"])


def _not_found(resource: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"{resource} not found.",
    )


def _conflict() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="A project slug or skill name is already in use.",
    )


@router.get("/stats", response_model=AdminDashboardStats)
def get_dashboard_stats(
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminDashboardStats:
    return AdminDashboardStats(**dashboard_stats(db))


@router.get("/projects", response_model=PaginatedResponse[ProjectAdminRead])
def get_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProjectAdminRead]:
    items, total, total_pages = list_admin_projects(db, page, page_size)
    return PaginatedResponse(
        items=[project_admin_read(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


@router.get("/projects/categories", response_model=list[str])
def get_project_categories(
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[str]:
    return list_content_categories(db)


@router.post(
    "/projects",
    response_model=ProjectAdminRead,
    status_code=status.HTTP_201_CREATED,
)
def post_project(
    payload: ProjectAdminCreate,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProjectAdminRead:
    try:
        project = create_project(db, payload)
    except IntegrityError as error:
        raise _conflict() from error
    return project_admin_read(project)


@router.patch("/projects/{project_id}", response_model=ProjectAdminRead)
def patch_project(
    project_id: int,
    payload: ProjectAdminUpdate,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProjectAdminRead:
    project = db.scalar(select(Project).where(Project.id == project_id))
    if project is None:
        raise _not_found("Project")
    try:
        project = update_project(db, project, payload)
    except IntegrityError as error:
        raise _conflict() from error
    return project_admin_read(project)


@router.get("/skills", response_model=PaginatedResponse[SkillAdminRead])
def get_skills(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SkillAdminRead]:
    items, total, total_pages = list_admin_skills(db, page, page_size)
    return PaginatedResponse(
        items=[skill_admin_read(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


@router.get("/skills/categories", response_model=list[str])
def get_skill_categories(
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[str]:
    return list_content_categories(db)


@router.post(
    "/skills",
    response_model=SkillAdminRead,
    status_code=status.HTTP_201_CREATED,
)
def post_skill(
    payload: SkillAdminCreate,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> SkillAdminRead:
    try:
        skill = create_skill(db, payload)
    except IntegrityError as error:
        raise _conflict() from error
    return skill_admin_read(skill)


@router.patch("/skills/{skill_id}", response_model=SkillAdminRead)
def patch_skill(
    skill_id: int,
    payload: SkillAdminUpdate,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> SkillAdminRead:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id))
    if skill is None:
        raise _not_found("Skill")
    try:
        skill = update_skill(db, skill, payload)
    except IntegrityError as error:
        raise _conflict() from error
    return skill_admin_read(skill)


@router.get("/messages", response_model=PaginatedResponse[ContactMessageAdminRead])
def get_messages(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    is_read: bool | None = Query(default=None),
    principal: AdminPrincipal = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ContactMessageAdminRead]:
    items, total, total_pages = list_admin_messages(db, page, page_size, is_read)
    return PaginatedResponse(
        items=[contact_message_admin_read(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


@router.patch("/messages/{message_id}", response_model=ContactMessageAdminRead)
def patch_message(
    message_id: int,
    payload: ContactMessageUpdate,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ContactMessageAdminRead:
    message = db.get(ContactMessage, message_id)
    if message is None:
        raise _not_found("Message")
    updated = update_contact_message(db, message, payload)
    return contact_message_admin_read(updated)


@router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_message(
    message_id: int,
    principal: AdminPrincipal = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    message = db.get(ContactMessage, message_id)
    if message is None:
        raise _not_found("Message")
    delete_contact_message(db, message)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
