"""Medical organization directory endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.session import get_db
from app.models.enums import RoleCode
from app.models.user import MedicalOrganization, User
from app.schemas.organization import (
    MedicalOrganizationCreate,
    MedicalOrganizationRead,
)
from app.services import organization_service

router = APIRouter(prefix="/organizations", tags=["Медицинские организации"])

STAFF_ROLES = (RoleCode.ADMIN, RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER)


@router.get("", response_model=list[MedicalOrganizationRead], summary="Справочник медицинских организаций")
def list_organizations(
    search: str | None = Query(default=None),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*STAFF_ROLES)),
) -> list[MedicalOrganization]:
    """Return the directory used by claim forms and registry filters."""
    return organization_service.list_organizations(
        db,
        search=search,
        include_inactive=include_inactive,
    )


@router.post(
    "",
    response_model=MedicalOrganizationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить медицинскую организацию (admin)",
)
def create_organization(
    payload: MedicalOrganizationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleCode.ADMIN)),
) -> MedicalOrganization:
    """Create a medical organization."""
    return organization_service.create_organization(db, payload)


@router.put(
    "/{organization_id}",
    response_model=MedicalOrganizationRead,
    summary="Изменить медицинскую организацию (admin)",
)
def update_organization(
    organization_id: int,
    payload: MedicalOrganizationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleCode.ADMIN)),
) -> MedicalOrganization:
    """Update a medical organization."""
    organization = organization_service.get_organization(db, organization_id)
    return organization_service.update_organization(db, organization, payload)
