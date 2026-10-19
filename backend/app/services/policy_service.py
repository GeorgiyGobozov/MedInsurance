"""Policy catalogue business logic."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import (
    InvalidPatientError,
    InvalidPolicyPeriodError,
    NotFoundError,
    PolicyNumberExistsError,
)
from app.models.enums import PolicyStatus, RoleCode
from app.models.policy import Policy
from app.models.user import User
from app.schemas.policy import PolicyCreate, PolicyUpdate


def list_policies(
    db: Session,
    *,
    page: int = 1,
    size: int = 20,
    search: str | None = None,
    status: PolicyStatus | None = None,
    patient_id: int | None = None,
    include_deleted: bool = False,
) -> tuple[list[Policy], int]:
    """Return a page of policies together with the total count.

    Args:
        db: Database session.
        page: 1-based page number.
        size: Page size.
        search: Case-insensitive substring of the policy number, program or patient name.
        status: Optional status filter.
        patient_id: Optional patient filter.
        include_deleted: Whether soft deleted policies are returned.

    Returns:
        Tuple of ``(items, total)``.
    """
    statement = select(Policy).options(selectinload(Policy.patient))
    count_statement = select(func.count(Policy.id))

    filters = []
    if not include_deleted:
        filters.append(Policy.deleted_at.is_(None))
    if status is not None:
        filters.append(Policy.status == status)
    if patient_id is not None:
        filters.append(Policy.patient_id == patient_id)
    if search:
        pattern = f"%{search.strip().lower()}%"
        filters.append(
            or_(
                func.lower(Policy.number).like(pattern),
                func.lower(Policy.program_name).like(pattern),
                Policy.patient.has(func.lower(User.full_name).like(pattern)),
            )
        )

    statement = statement.where(*filters)
    count_statement = count_statement.where(*filters)

    total = db.scalar(count_statement) or 0
    items = list(
        db.scalars(
            statement.order_by(Policy.id.desc()).offset((page - 1) * size).limit(size)
        ).all()
    )
    return items, total


def get_policy(db: Session, policy_id: int, *, include_deleted: bool = False) -> Policy:
    """Fetch a policy or raise a domain error.

    Args:
        db: Database session.
        policy_id: Policy identifier.
        include_deleted: Whether soft deleted policies are returned.

    Returns:
        Policy instance.

    Raises:
        NotFoundError: If the policy does not exist or is soft deleted.
    """
    policy = db.get(Policy, policy_id)
    if policy is None or (policy.is_deleted and not include_deleted):
        raise NotFoundError("Полис не найден")
    return policy


def _ensure_patient(db: Session, patient_id: int) -> User:
    """Validate that a user exists and has the patient role.

    Args:
        db: Database session.
        patient_id: Candidate patient identifier.

    Returns:
        The patient user.

    Raises:
        NotFoundError: If the user does not exist.
        InvalidPatientError: If the user is not a patient.
    """
    user = db.get(User, patient_id)
    if user is None:
        raise NotFoundError("Пациент не найден")
    if user.role is not RoleCode.PATIENT:
        raise InvalidPatientError("Полис можно привязать только к пользователю с ролью patient")
    return user


def create_policy(db: Session, payload: PolicyCreate) -> Policy:
    """Create a policy.

    Args:
        db: Database session.
        payload: Validated policy data.

    Returns:
        Persisted policy.

    Raises:
        PolicyNumberExistsError: If the number is already used.
    """
    _ensure_patient(db, payload.patient_id)
    policy = Policy(**payload.model_dump())
    db.add(policy)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise PolicyNumberExistsError(f"Полис с номером {payload.number} уже существует") from exc
    db.refresh(policy)
    return policy


def update_policy(db: Session, policy: Policy, payload: PolicyUpdate) -> Policy:
    """Apply a partial update to a policy.

    Args:
        db: Database session.
        policy: Policy to update.
        payload: Fields to change.

    Returns:
        Updated policy.

    Raises:
        NotFoundError: If the target patient does not exist.
        InvalidPatientError: If the target patient has a non-patient role.
        PolicyNumberExistsError: If the new number is already used.
        InvalidPolicyPeriodError: If the resulting validity period is inverted.
    """
    changes: dict[str, Any] = payload.model_dump(exclude_unset=True)

    if "patient_id" in changes and changes["patient_id"] != policy.patient_id:
        _ensure_patient(db, changes["patient_id"])

    # Validate the merged period before mutating the instance so a failed request does not
    # leave a half-updated object in the session.
    new_valid_from = changes.get("valid_from", policy.valid_from)
    new_valid_to = changes.get("valid_to", policy.valid_to)
    if new_valid_to < new_valid_from:
        raise InvalidPolicyPeriodError("Дата окончания полиса не может быть раньше даты начала")

    for field, value in changes.items():
        setattr(policy, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise PolicyNumberExistsError("Полис с таким номером уже существует") from exc
    db.refresh(policy)
    return policy


def soft_delete_policy(db: Session, policy: Policy) -> None:
    """Mark a policy as deleted without removing the row.

    Args:
        db: Database session.
        policy: Policy to hide.
    """
    policy.deleted_at = datetime.now(timezone.utc)
    policy.status = PolicyStatus.BLOCKED
    db.commit()
