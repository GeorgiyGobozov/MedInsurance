"""Dashboard aggregate endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.session import get_db
from app.models.enums import RoleCode
from app.models.user import User
from app.schemas.report import DashboardSummary
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Отчётность"])

STAFF_ROLES = (RoleCode.ADMIN, RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER)


@router.get("/summary", response_model=DashboardSummary, summary="Сводные показатели")
def summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*STAFF_ROLES)),
) -> DashboardSummary:
    """Return counters, amounts and recent claims for the dashboard."""
    return report_service.build_summary(db)
