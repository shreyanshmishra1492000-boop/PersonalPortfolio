from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.project import ProjectPublic
from app.services.portfolio_service import get_project_by_slug, paginated_projects

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=PaginatedResponse[ProjectPublic])
def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=100),
    category: str | None = Query(default=None, min_length=1, max_length=80),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProjectPublic]:
    items, total, total_pages = paginated_projects(db, page, page_size, category)
    return PaginatedResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


@router.get("/{slug}", response_model=ProjectPublic)
def project_detail(slug: str, db: Session = Depends(get_db)) -> ProjectPublic:
    project = get_project_by_slug(db, slug)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )
    return ProjectPublic.model_validate(project)
