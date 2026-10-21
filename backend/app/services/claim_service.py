"""Claim business logic: drafts, queues, review workflow and finance hand-off."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import (
    ClaimLockedError,
    InvalidTransitionError,
    NotFoundError,
    PermissionDeniedError,
    PolicyNotAvailableError,
)
from app.db.base import utcnow
from app.models.claim import Claim, ClaimStatusHistory
from app.models.enums import ClaimHistoryAction, ClaimStatus, PaymentStatus, RoleCode
from app.models.payment import Payment
from app.models.policy import Policy
from app.models.user import MedicalOrganization, User
from app.schemas.claim import (
    ClaimCreate,
    ClaimUpdate,
    FinanceDecisionRequest,
    MedicalDecisionRequest,
    PolicyCheckRequest,
)
from app.services import notification_service

# Every employee role may read foreign claims; the queue scope decides what is actionable.
STAFF_READ_ROLES: frozenset[RoleCode] = frozenset(
    {RoleCode.ADMIN, RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER}
)

# Default queue shown to an employee when no explicit status filter is supplied.
QUEUE_STATUSES: dict[RoleCode, tuple[ClaimStatus, ...]] = {
    RoleCode.OPERATOR: (ClaimStatus.SUBMITTED,),
    RoleCode.DOCTOR: (ClaimStatus.POLICY_CHECK_OK, ClaimStatus.MEDICAL_REVIEW),
    RoleCode.FINANCIER: (ClaimStatus.APPROVED, ClaimStatus.FINANCE_REVIEW, ClaimStatus.FINANCE_APPROVED),
}


def build_claim_number(claim_id: int, created_at: datetime | None = None) -> str:
    """Build a human readable claim number.

    Args:
        claim_id: Primary key of the claim.
        created_at: Creation timestamp; ``now`` is used when omitted.

    Returns:
        Number in the form ``CLM-2026-000123``.
    """
    moment = created_at or datetime.now(timezone.utc)
    return f"CLM-{moment.year}-{claim_id:06d}"


def can_view_claim(user: User, claim: Claim) -> bool:
    """Check whether a user may read a claim.

    Args:
        user: Authenticated user.
        claim: Claim to read.

    Returns:
        ``True`` for the author and for staff roles, ``False`` otherwise.
    """
    return claim.author_id == user.id or user.role in STAFF_READ_ROLES


def _ensure_policy_belongs_to_author(db: Session, policy_id: int | None, author: User) -> None:
    """Validate that the selected policy exists and belongs to the claim author."""
    if policy_id is None:
        return
    policy = db.get(Policy, policy_id)
    if policy is None or policy.is_deleted:
        raise NotFoundError("Полис не найден")
    if policy.patient_id != author.id:
        raise PermissionDeniedError("Нельзя использовать полис другого застрахованного")


def _ensure_medical_organization(db: Session, medical_organization_id: int | None) -> None:
    """Validate that an optional medical organization exists."""
    if medical_organization_id is None:
        return
    organization = db.get(MedicalOrganization, medical_organization_id)
    if organization is None or not organization.is_active:
        raise NotFoundError("Медицинская организация не найдена")


def log_history(
    db: Session,
    claim: Claim,
    *,
    user_id: int | None,
    from_status: ClaimStatus | None,
    to_status: ClaimStatus,
    action: ClaimHistoryAction,
    comment: str | None = None,
) -> ClaimStatusHistory:
    """Append an audit record to the claim history."""
    entry = ClaimStatusHistory(
        claim_id=claim.id,
        user_id=user_id,
        from_status=from_status,
        to_status=to_status,
        action=action,
        comment=comment,
        created_at=utcnow(),
    )
    db.add(entry)
    return entry


def _set_status(
    db: Session,
    claim: Claim,
    user: User,
    to_status: ClaimStatus,
    *,
    action: ClaimHistoryAction = ClaimHistoryAction.STATUS_CHANGE,
    comment: str | None = None,
) -> None:
    """Change the claim status and append a history record."""
    previous = claim.status
    claim.status = to_status
    log_history(
        db,
        claim,
        user_id=user.id,
        from_status=previous,
        to_status=to_status,
        action=action,
        comment=comment,
    )


def _require_status(claim: Claim, *allowed: ClaimStatus) -> None:
    """Raise a domain error when the claim is not in one of the expected statuses."""
    if claim.status not in allowed:
        expected = ", ".join(status.value for status in allowed)
        raise InvalidTransitionError(
            f"Действие недоступно в статусе {claim.status.value}; ожидается {expected}",
        )


def create_draft(db: Session, author: User, payload: ClaimCreate) -> Claim:
    """Create a claim in ``DRAFT`` status owned by the current user."""
    _ensure_policy_belongs_to_author(db, payload.policy_id, author)
    _ensure_medical_organization(db, payload.medical_organization_id)

    claim = Claim(
        **payload.model_dump(),
        author_id=author.id,
        status=ClaimStatus.DRAFT,
        # ``number`` is NOT NULL and unique; a temporary value lets the INSERT run before the
        # primary key (used inside the business number) is known.
        number=f"TMP-{uuid4().hex[:20]}",
    )
    db.add(claim)
    db.flush()
    claim.number = build_claim_number(claim.id, claim.created_at)
    log_history(
        db,
        claim,
        user_id=author.id,
        from_status=None,
        to_status=ClaimStatus.DRAFT,
        action=ClaimHistoryAction.CREATED,
        comment="Черновик заявки создан",
    )
    db.commit()
    db.refresh(claim)
    return claim


def get_claim(db: Session, claim_id: int) -> Claim:
    """Fetch a claim by id or raise :class:`NotFoundError`."""
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise NotFoundError("Заявка не найдена")
    return claim


def get_claim_for_user(db: Session, claim_id: int, user: User) -> Claim:
    """Fetch a claim if the user is allowed to read it."""
    claim = get_claim(db, claim_id)
    if not can_view_claim(user, claim):
        raise PermissionDeniedError("Нет доступа к этой заявке")
    return claim


_CLAIM_DETAIL_OPTIONS = (
    selectinload(Claim.policy),
    selectinload(Claim.author),
    selectinload(Claim.medical_organization),
    selectinload(Claim.assigned_operator),
    selectinload(Claim.assigned_doctor),
    selectinload(Claim.history),
    selectinload(Claim.files),
)


def _load_claim_detail(db: Session, claim_id: int) -> Claim | None:
    """Load a claim with every relation rendered by the detail card."""
    return db.scalar(select(Claim).where(Claim.id == claim_id).options(*_CLAIM_DETAIL_OPTIONS))


def list_claims(
    db: Session,
    user: User,
    *,
    page: int = 1,
    size: int = 20,
    status: ClaimStatus | None = None,
    search: str | None = None,
    scope: Literal["operator", "doctor", "finance"] | None = None,
    only_mine: bool = False,
) -> tuple[list[Claim], int]:
    """Return a page of claims visible to the user.

    Patients always see their own claims only. Employees see the whole register; ``scope``
    narrows the queue to the statuses relevant for their role, and ``search`` matches the
    claim number, patient name or policy number.

    Args:
        db: Database session.
        user: Authenticated user.
        page: 1-based page number.
        size: Page size.
        status: Optional explicit status filter.
        search: Optional substring search.
        scope: Role queue shortcut.
        only_mine: Force the author filter even for staff.

    Returns:
        Tuple of ``(items, total)``.
    """
    filters = []
    if user.role is RoleCode.PATIENT or only_mine:
        filters.append(Claim.author_id == user.id)

    if status is not None:
        filters.append(Claim.status == status)
    elif scope is not None:
        scope_role = {
            "operator": RoleCode.OPERATOR,
            "doctor": RoleCode.DOCTOR,
            "finance": RoleCode.FINANCIER,
        }[scope]
        filters.append(Claim.status.in_(QUEUE_STATUSES[scope_role]))

    if search:
        pattern = f"%{search.strip().lower()}%"
        filters.append(
            or_(
                func.lower(Claim.number).like(pattern),
                Claim.author.has(func.lower(User.full_name).like(pattern)),
                Claim.policy.has(func.lower(Policy.number).like(pattern)),
            )
        )

    total = db.scalar(select(func.count(Claim.id)).where(*filters)) or 0
    statement = (
        select(Claim)
        .where(*filters)
        .options(
            selectinload(Claim.author),
            selectinload(Claim.policy),
            selectinload(Claim.medical_organization),
        )
        .order_by(Claim.id.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    return list(db.scalars(statement).all()), total


def list_own_claims(
    db: Session,
    user: User,
    *,
    page: int = 1,
    size: int = 20,
    status: ClaimStatus | None = None,
) -> tuple[list[Claim], int]:
    """Backward compatible wrapper that lists the current patient's claims."""
    return list_claims(db, user, page=page, size=size, status=status, only_mine=True)


def update_draft(db: Session, claim: Claim, user: User, payload: ClaimUpdate) -> Claim:
    """Update a claim draft."""
    if claim.author_id != user.id:
        raise PermissionDeniedError("Редактировать заявку может только её автор")
    if not claim.is_editable:
        raise ClaimLockedError(f"Заявку в статусе {claim.status.value} нельзя редактировать")

    changes = payload.model_dump(exclude_unset=True)
    if "policy_id" in changes:
        _ensure_policy_belongs_to_author(db, changes["policy_id"], user)
    if "medical_organization_id" in changes:
        _ensure_medical_organization(db, changes["medical_organization_id"])

    if not changes:
        return claim

    for field, value in changes.items():
        setattr(claim, field, value)

    log_history(
        db,
        claim,
        user_id=user.id,
        from_status=claim.status,
        to_status=claim.status,
        action=ClaimHistoryAction.UPDATED,
        comment="Черновик изменён",
    )
    db.commit()
    db.refresh(claim)
    return claim


def submit_claim(db: Session, claim: Claim, user: User) -> Claim:
    """Send a draft to the operator queue.

    Args:
        db: Database session.
        claim: Claim to submit.
        user: Authenticated patient.

    Returns:
        Updated claim.

    Raises:
        PermissionDeniedError: If the user is not the author.
        InvalidTransitionError: If the claim is not a draft or has no policy/service.
        PolicyNotAvailableError: If the selected policy is missing or deleted.
    """
    if claim.author_id != user.id:
        raise PermissionDeniedError("Отправить заявку может только её автор")
    _require_status(claim, ClaimStatus.DRAFT)

    if claim.policy_id is None:
        raise PolicyNotAvailableError("Перед отправкой выберите полис")
    policy = db.get(Policy, claim.policy_id)
    if policy is None or policy.is_deleted:
        raise PolicyNotAvailableError("Полис недоступен")
    if not (claim.service_description or "").strip():
        raise InvalidTransitionError("Перед отправкой опишите медицинскую услугу")

    claim.submitted_at = utcnow()
    _set_status(
        db,
        claim,
        user,
        ClaimStatus.SUBMITTED,
        comment="Заявка отправлена на рассмотрение",
    )
    notification_service.notify_user(
        db,
        user.id,
        claim=claim,
        title="Заявка отправлена",
        message=f"Заявка {claim.number} принята и передана оператору.",
        kind="claim-submitted",
    )
    notification_service.notify_role(
        db,
        RoleCode.OPERATOR,
        claim=claim,
        title="Новая заявка в очереди",
        message=f"Заявка {claim.number} ожидает проверки полиса.",
        kind="queue",
    )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def policy_check(db: Session, claim: Claim, user: User, payload: PolicyCheckRequest) -> Claim:
    """Confirm or reject a submitted claim after the policy check."""
    _require_status(claim, ClaimStatus.SUBMITTED)
    claim.assigned_operator_id = user.id
    claim.policy_checked_at = utcnow()
    claim.policy_check_comment = (payload.comment or "").strip() or None

    if payload.approved:
        _set_status(
            db,
            claim,
            user,
            ClaimStatus.POLICY_CHECK_OK,
            comment=claim.policy_check_comment or "Полис проверен, лимиты подтверждены",
        )
        notification_service.notify_user(
            db,
            claim.author_id,
            claim=claim,
            title="Полис подтверждён",
            message=f"По заявке {claim.number} полис проверен. Заявка передана врачу-эксперту.",
            kind="policy-ok",
        )
        notification_service.notify_role(
            db,
            RoleCode.DOCTOR,
            claim=claim,
            title="Заявка на медицинскую экспертизу",
            message=f"Заявка {claim.number} ожидает медицинского заключения.",
            kind="queue",
        )
    else:
        _set_status(
            db,
            claim,
            user,
            ClaimStatus.REJECTED,
            comment=claim.policy_check_comment,
        )
        notification_service.notify_user(
            db,
            claim.author_id,
            claim=claim,
            title="Заявка отклонена",
            message=f"Заявка {claim.number} отклонена на проверке полиса: {claim.policy_check_comment}",
            kind="rejected",
        )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def start_medical_review(db: Session, claim: Claim, user: User) -> Claim:
    """Move a policy-checked claim into the doctor's active review."""
    _require_status(claim, ClaimStatus.POLICY_CHECK_OK)
    claim.assigned_doctor_id = user.id
    _set_status(
        db,
        claim,
        user,
        ClaimStatus.MEDICAL_REVIEW,
        comment="Заявка взята в медицинскую экспертизу",
    )
    notification_service.notify_user(
        db,
        claim.author_id,
        claim=claim,
        title="Идёт медицинская экспертиза",
        message=f"Врач-эксперт приступил к рассмотрению заявки {claim.number}.",
        kind="medical-review",
    )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def medical_decision(
    db: Session,
    claim: Claim,
    user: User,
    payload: MedicalDecisionRequest,
) -> Claim:
    """Record the medical expert decision."""
    _require_status(claim, ClaimStatus.POLICY_CHECK_OK, ClaimStatus.MEDICAL_REVIEW)
    claim.assigned_doctor_id = user.id
    claim.medical_decision_at = utcnow()
    claim.medical_comment = (payload.comment or "").strip() or None

    if payload.decision == "APPROVED":
        amount = payload.approved_amount if payload.approved_amount is not None else claim.requested_amount
        claim.approved_amount = amount
        _set_status(
            db,
            claim,
            user,
            ClaimStatus.APPROVED,
            comment=claim.medical_comment or "Медицинская экспертиза: одобрено",
        )
        notification_service.notify_user(
            db,
            claim.author_id,
            claim=claim,
            title="Заявка одобрена",
            message=f"Заявка {claim.number} прошла медицинскую экспертизу и передана в финансовый отдел.",
            kind="approved",
        )
        notification_service.notify_role(
            db,
            RoleCode.FINANCIER,
            claim=claim,
            title="Заявка на финансовое согласование",
            message=f"Заявка {claim.number} ожидает расчёта суммы.",
            kind="queue",
        )
    else:
        _set_status(
            db,
            claim,
            user,
            ClaimStatus.REJECTED,
            comment=claim.medical_comment,
        )
        notification_service.notify_user(
            db,
            claim.author_id,
            claim=claim,
            title="Заявка отклонена",
            message=f"Заявка {claim.number} отклонена по результатам экспертизы: {claim.medical_comment}",
            kind="rejected",
        )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def start_finance_review(db: Session, claim: Claim, user: User, comment: str | None = None) -> Claim:
    """Move an approved claim into the finance queue."""
    _require_status(claim, ClaimStatus.APPROVED)
    claim.finance_comment = (comment or "").strip() or None
    _set_status(
        db,
        claim,
        user,
        ClaimStatus.FINANCE_REVIEW,
        comment=claim.finance_comment or "Заявка принята в финансовый анализ",
    )
    notification_service.notify_user(
        db,
        claim.author_id,
        claim=claim,
        title="Финансовое согласование",
        message=f"По заявке {claim.number} рассчитывается сумма к оплате.",
        kind="finance",
    )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def finance_decision(
    db: Session,
    claim: Claim,
    user: User,
    payload: FinanceDecisionRequest,
) -> Claim:
    """Approve or reject the payment amount and reimbursement type."""
    _require_status(claim, ClaimStatus.FINANCE_REVIEW, ClaimStatus.FINANCE_APPROVED)
    claim.financed_at = utcnow()
    claim.finance_comment = (payload.comment or "").strip() or None

    if payload.decision == "REJECTED":
        _set_status(
            db,
            claim,
            user,
            ClaimStatus.REJECTED,
            comment=claim.finance_comment,
        )
        notification_service.notify_user(
            db,
            claim.author_id,
            claim=claim,
            title="Заявка отклонена",
            message=f"Заявка {claim.number} отклонена на финансовом согласовании: {claim.finance_comment}",
            kind="rejected",
        )
        db.commit()
        return get_claim_detail(db, claim.id, user)

    assert payload.payment_type is not None
    assert payload.approved_amount is not None

    if claim.policy is None:
        raise PolicyNotAvailableError("Для оплаты к заявке должен быть привязан полис")
    remaining = Decimal(claim.policy.remaining_limit)
    previous_amount = Decimal(claim.approved_amount or 0)
    # Re-approval may adjust the sum; compare against the limit without the old reservation.
    available = remaining + previous_amount
    if payload.approved_amount > available:
        raise PolicyNotAvailableError(
            f"Сумма превышает остаток лимита полиса ({available:.2f} ₽)",
        )

    claim.payment_type = payload.payment_type
    claim.approved_amount = payload.approved_amount
    claim.policy.used_amount = Decimal(claim.policy.used_amount) - previous_amount + payload.approved_amount
    _set_status(
        db,
        claim,
        user,
        ClaimStatus.FINANCE_APPROVED,
        comment=claim.finance_comment or "Сумма согласована",
    )

    payment = claim.payments[0] if claim.payments else None
    if payment is None:
        payment = Payment(
            claim_id=claim.id,
            payment_type=payload.payment_type,
            amount=payload.approved_amount,
            status=PaymentStatus.PLANNED,
            comment=claim.finance_comment,
        )
        db.add(payment)
    else:
        payment.payment_type = payload.payment_type
        payment.amount = payload.approved_amount
        payment.comment = claim.finance_comment

    notification_service.notify_user(
        db,
        claim.author_id,
        claim=claim,
        title="Сумма согласована",
        message=(
            f"По заявке {claim.number} согласована оплата {payload.approved_amount:.2f} ₽ "
            f"({'авансовая' if payload.payment_type.value == 'ADVANCE' else 'фактовая'} оплата)."
        ),
        kind="finance-approved",
    )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def add_comment(db: Session, claim: Claim, user: User, text: str) -> Claim:
    """Append a free-form comment to the audit trail."""
    cleaned = text.strip()
    if not cleaned:
        raise InvalidTransitionError("Комментарий не может быть пустым")
    log_history(
        db,
        claim,
        user_id=user.id,
        from_status=claim.status,
        to_status=claim.status,
        action=ClaimHistoryAction.COMMENT,
        comment=cleaned,
    )
    db.commit()
    return get_claim_detail(db, claim.id, user)


def get_claim_detail(db: Session, claim_id: int, user: User) -> Claim:
    """Load a claim with every relation needed by the detail card."""
    claim = _load_claim_detail(db, claim_id)
    if claim is None:
        raise NotFoundError("Заявка не найдена")
    if not can_view_claim(user, claim):
        raise PermissionDeniedError("Нет доступа к этой заявке")
    return claim
