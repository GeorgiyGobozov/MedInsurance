"""Payment registry endpoints including Excel export."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.session import get_db
from app.models.enums import RegistryStatus, RoleCode
from app.models.payment import PaymentRegistry
from app.models.user import User
from app.schemas.common import Page
from app.schemas.registry import RegistryCreate, RegistryRead
from app.services import registry_service

router = APIRouter(prefix="/registries", tags=["Реестры"])

FINANCE_ROLES = (RoleCode.FINANCIER, RoleCode.ADMIN)


@router.get("", response_model=Page[RegistryRead], summary="Список реестров")
def list_registries(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status_filter: RegistryStatus | None = Query(default=None, alias="status"),
    medical_organization_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*FINANCE_ROLES)),
) -> Page[RegistryRead]:
    """Return a paginated list of payment registries."""
    items, total = registry_service.list_registries(
        db,
        page=page,
        size=size,
        status=status_filter,
        medical_organization_id=medical_organization_id,
    )
    return Page[RegistryRead].build(
        [RegistryRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.post(
    "",
    response_model=RegistryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Сформировать реестр из одобренных заявок",
)
def create_registry(
    payload: RegistryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*FINANCE_ROLES)),
) -> PaymentRegistry:
    """Build a registry for one medical organization and period."""
    return registry_service.create_registry(db, current_user, payload)


@router.get("/{registry_id}", response_model=RegistryRead, summary="Реестр по идентификатору")
def get_registry(
    registry_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*FINANCE_ROLES)),
) -> PaymentRegistry:
    """Return a registry with its payment lines."""
    return registry_service.get_registry(db, registry_id)


@router.post(
    "/{registry_id}/status",
    response_model=RegistryRead,
    summary="Перевести реестр в SENT или PAID",
)
def change_status(
    registry_id: int,
    target: RegistryStatus = Query(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*FINANCE_ROLES)),
) -> PaymentRegistry:
    """Advance the registry lifecycle."""
    registry = registry_service.get_registry(db, registry_id)
    return registry_service.advance_status(db, registry, target)


@router.get("/{registry_id}/export", summary="Экспорт реестра в Excel")
def export_registry(
    registry_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*FINANCE_ROLES)),
) -> Response:
    """Download the registry as an XLSX file."""
    registry = registry_service.get_registry(db, registry_id)
    content, filename = registry_service.export_registry(registry)
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
