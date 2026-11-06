"""Medical organization directory."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEntityError, NotFoundError
from app.models.user import MedicalOrganization
from app.schemas.organization import MedicalOrganizationCreate


def list_organizations(
    db: Session,
    *,
    search: str | None = None,
    include_inactive: bool = False,
) -> list[MedicalOrganization]:
    """Return the medical organization directory."""
    filters = []
    if not include_inactive:
        filters.append(MedicalOrganization.is_active.is_(True))
    if search:
        pattern = f"%{search.strip().lower()}%"
        filters.append(
            or_(
                func.lower(MedicalOrganization.name).like(pattern),
                func.lower(MedicalOrganization.inn).like(pattern),
            )
        )
    return list(
        db.scalars(
            select(MedicalOrganization).where(*filters).order_by(MedicalOrganization.name.asc())
        ).all()
    )


def get_organization(db: Session, organization_id: int) -> MedicalOrganization:
    """Fetch an organization or raise :class:`NotFoundError`."""
    organization = db.get(MedicalOrganization, organization_id)
    if organization is None:
        raise NotFoundError("Медицинская организация не найдена")
    return organization


def create_organization(
    db: Session,
    payload: MedicalOrganizationCreate,
) -> MedicalOrganization:
    """Create an organization, mapping duplicate INN to a domain error."""
    organization = MedicalOrganization(**payload.model_dump())
    db.add(organization)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEntityError("Организация с таким ИНН уже существует") from exc
    db.refresh(organization)
    return organization


def update_organization(
    db: Session,
    organization: MedicalOrganization,
    payload: MedicalOrganizationCreate,
) -> MedicalOrganization:
    """Replace the editable attributes of an organization."""
    for field, value in payload.model_dump().items():
        setattr(organization, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEntityError("Организация с таким ИНН уже существует") from exc
    db.refresh(organization)
    return organization
