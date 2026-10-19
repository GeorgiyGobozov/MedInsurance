"""Policy catalogue endpoints (admin CRUD, operator read access)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.session import get_db
from app.models.enums import PolicyStatus, RoleCode
from app.models.policy import Policy
from app.models.user import User
from app.schemas.common import Page
from app.schemas.policy import PolicyCreate, PolicyRead, PolicyUpdate
from app.services import policy_service

router = APIRouter(prefix="/policies", tags=["Полисы"])

# Policy management is an admin function (US 1.5). Operators need read access for the
# policy check flow introduced in Sprint 2, so reading is shared while writes stay admin-only.
READ_ROLES: tuple[RoleCode, ...] = (RoleCode.ADMIN, RoleCode.OPERATOR)
ADMIN_ONLY: tuple[RoleCode, ...] = (RoleCode.ADMIN,)


@router.get(
    "",
    response_model=Page[PolicyRead],
    summary="Список полисов (пагинация, поиск)",
)
def list_policies(
    page: int = Query(default=1, ge=1, description="Номер страницы"),
    size: int = Query(default=20, ge=1, le=100, description="Размер страницы"),
    search: str | None = Query(default=None, description="Поиск по номеру, программе или ФИО"),
    status_filter: PolicyStatus | None = Query(default=None, alias="status"),
    patient_id: int | None = Query(default=None, gt=0),
    include_deleted: bool = Query(default=False, description="Показать удалённые полисы"),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*READ_ROLES)),
) -> Page[PolicyRead]:
    """Return a paginated list of policies.

    Args:
        page: 1-based page number.
        size: Page size.
        search: Substring search over number, program and patient name.
        status_filter: Optional status filter.
        patient_id: Optional patient filter.
        include_deleted: Include soft deleted policies.
        db: Database session.

    Returns:
        Page of policies.
    """
    items, total = policy_service.list_policies(
        db,
        page=page,
        size=size,
        search=search,
        status=status_filter,
        patient_id=patient_id,
        include_deleted=include_deleted,
    )
    return Page[PolicyRead].build(
        [PolicyRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/mine",
    response_model=Page[PolicyRead],
    summary="Мои полисы (patient)",
)
def list_my_policies(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=100, ge=1, le=100),
    status_filter: PolicyStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleCode.PATIENT)),
) -> Page[PolicyRead]:
    """Return the policies issued to the current patient.

    The patient has no access to the full catalogue (US 1.5), but needs the list to attach a
    policy to a claim draft.

    Args:
        page: 1-based page number.
        size: Page size.
        status_filter: Optional status filter.
        db: Database session.
        current_user: Authenticated patient.

    Returns:
        Page of the patient's policies.
    """
    items, total = policy_service.list_policies(
        db,
        page=page,
        size=size,
        status=status_filter,
        patient_id=current_user.id,
    )
    return Page[PolicyRead].build(
        [PolicyRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.post(
    "",
    response_model=PolicyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать полис (admin)",
    responses={409: {"description": "Номер полиса уже существует"}},
)
def create_policy(
    payload: PolicyCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*ADMIN_ONLY)),
) -> Policy:
    """Create a policy in the catalogue.

    Args:
        payload: Policy data.
        db: Database session.

    Returns:
        Created policy.
    """
    return policy_service.create_policy(db, payload)


@router.get(
    "/{policy_id}",
    response_model=PolicyRead,
    summary="Полис по идентификатору",
    responses={404: {"description": "Полис не найден"}},
)
def get_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*READ_ROLES)),
) -> Policy:
    """Return a single policy.

    Args:
        policy_id: Policy identifier.
        db: Database session.

    Returns:
        Policy instance.
    """
    return policy_service.get_policy(db, policy_id)


@router.patch(
    "/{policy_id}",
    response_model=PolicyRead,
    summary="Изменить полис (admin)",
    responses={
        404: {"description": "Полис не найден"},
        409: {"description": "Номер полиса уже существует"},
        422: {"description": "Некорректный период действия"},
    },
)
def update_policy(
    policy_id: int,
    payload: PolicyUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*ADMIN_ONLY)),
) -> Policy:
    """Apply a partial update to a policy.

    Args:
        policy_id: Policy identifier.
        payload: Fields to change.
        db: Database session.

    Returns:
        Updated policy.
    """
    policy = policy_service.get_policy(db, policy_id)
    return policy_service.update_policy(db, policy, payload)


@router.delete(
    "/{policy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить полис (soft delete, admin)",
    responses={404: {"description": "Полис не найден"}},
)
def delete_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(*ADMIN_ONLY)),
) -> Response:
    """Soft delete a policy.

    Args:
        policy_id: Policy identifier.
        db: Database session.

    Returns:
        Empty 204 response.
    """
    policy = policy_service.get_policy(db, policy_id)
    policy_service.soft_delete_policy(db, policy)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
