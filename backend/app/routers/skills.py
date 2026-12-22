from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.skill import SkillPublic
from app.services.portfolio_service import paginated_skills

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=PaginatedResponse[SkillPublic])
def list_skills(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=100),
    category: str | None = Query(default=None, min_length=1, max_length=80),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SkillPublic]:
    items, total, total_pages = paginated_skills(db, page, page_size, category)
    return PaginatedResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )
