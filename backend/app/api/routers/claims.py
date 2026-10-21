"""Claim endpoints: drafts, queues, review workflow, documents and comments."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.core.exceptions import FileTooLargeError, FileValidationError, PermissionDeniedError
from app.core.config import settings
from app.db.session import get_db
from app.models.claim import Claim
from app.models.enums import ClaimStatus, RoleCode
from app.models.user import User
from app.schemas.claim import (
    ClaimCreate,
    ClaimDetail,
    ClaimFileRead,
    ClaimRead,
    ClaimUpdate,
    FinanceDecisionRequest,
    FinanceStartRequest,
    MedicalDecisionRequest,
    PolicyCheckRequest,
)
from app.schemas.common import MessageResponse, Page
from app.services import claim_service, file_service

router = APIRouter(prefix="/claims", tags=["Заявки"])

PATIENT_ONLY = (RoleCode.PATIENT,)
OPERATOR_ROLES = (RoleCode.OPERATOR, RoleCode.ADMIN)
DOCTOR_ROLES = (RoleCode.DOCTOR, RoleCode.ADMIN)
FINANCE_ROLES = (RoleCode.FINANCIER, RoleCode.ADMIN)
ALL_STAFF = (RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER, RoleCode.ADMIN)


@router.post(
    "",
    response_model=ClaimDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Создать черновик заявки (patient)",
    responses={
        403: {"description": "Полис принадлежит другому пациенту"},
        404: {"description": "Полис или медорганизация не найдены"},
    },
)
def create_claim(
    payload: ClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*PATIENT_ONLY)),
) -> Claim:
    """Create a claim draft owned by the current patient."""
    return claim_service.create_draft(db, current_user, payload)


@router.get(
    "",
    response_model=Page[ClaimRead],
    summary="Список заявок: свои для пациента, очередь для сотрудников",
)
def list_claims(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status_filter: ClaimStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, description="Номер заявки, пациент или полис"),
    scope: Literal["operator", "doctor", "finance"] | None = Query(default=None),
    mine: bool = Query(default=False, description="Только свои заявки"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[ClaimRead]:
    """Return a paginated claim list filtered by the current role."""
    items, total = claim_service.list_claims(
        db,
        current_user,
        page=page,
        size=size,
        status=status_filter,
        search=search,
        scope=scope,
        only_mine=mine,
    )
    return Page[ClaimRead].build(
        [ClaimRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/queue",
    response_model=Page[ClaimRead],
    summary="Очередь текущей роли (operator / doctor / finance)",
)
def role_queue(
    scope: Literal["operator", "doctor", "finance"] = Query(...),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status_filter: ClaimStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ALL_STAFF)),
) -> Page[ClaimRead]:
    """Return the actionable queue of a role."""
    items, total = claim_service.list_claims(
        db,
        current_user,
        page=page,
        size=size,
        status=status_filter,
        search=search,
        scope=scope,
    )
    return Page[ClaimRead].build(
        [ClaimRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{claim_id}",
    response_model=ClaimDetail,
    summary="Карточка заявки",
    responses={
        403: {"description": "Нет доступа к заявке"},
        404: {"description": "Заявка не найдена"},
    },
)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Claim:
    """Return a claim with its policy, documents and audit trail."""
    return claim_service.get_claim_detail(db, claim_id, current_user)


@router.patch(
    "/{claim_id}",
    response_model=ClaimDetail,
    summary="Изменить черновик заявки (автор, только DRAFT)",
    responses={
        403: {"description": "Пользователь не является автором"},
        404: {"description": "Заявка не найдена"},
        409: {"description": "Заявка уже не черновик"},
    },
)
def update_claim(
    claim_id: int,
    payload: ClaimUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*PATIENT_ONLY)),
) -> Claim:
    """Update a claim while it is still a draft."""
    claim = claim_service.get_claim(db, claim_id)
    claim_service.update_draft(db, claim, current_user, payload)
    return claim_service.get_claim_detail(db, claim_id, current_user)


@router.post(
    "/{claim_id}/submit",
    response_model=ClaimDetail,
    summary="Отправить заявку на рассмотрение (patient)",
)
def submit_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*PATIENT_ONLY)),
) -> Claim:
    """Move the author's draft to the operator queue."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.submit_claim(db, claim, current_user)


@router.post(
    "/{claim_id}/policy-check",
    response_model=ClaimDetail,
    summary="Проверка полиса оператором",
)
def policy_check(
    claim_id: int,
    payload: PolicyCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*OPERATOR_ROLES)),
) -> Claim:
    """Confirm the policy or reject the claim with a mandatory reason."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.policy_check(db, claim, current_user, payload)


@router.post(
    "/{claim_id}/medical-review",
    response_model=ClaimDetail,
    summary="Взять заявку в медицинскую экспертизу (doctor)",
)
def start_medical_review(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*DOCTOR_ROLES)),
) -> Claim:
    """Move a policy-checked claim into the active medical review."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.start_medical_review(db, claim, current_user)


@router.post(
    "/{claim_id}/medical-decision",
    response_model=ClaimDetail,
    summary="Медицинское заключение (doctor)",
)
def medical_decision(
    claim_id: int,
    payload: MedicalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*DOCTOR_ROLES)),
) -> Claim:
    """Approve or reject the claim after the medical review."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.medical_decision(db, claim, current_user, payload)


@router.post(
    "/{claim_id}/finance-start",
    response_model=ClaimDetail,
    summary="Принять заявку в финансовый анализ (financier)",
)
def start_finance_review(
    claim_id: int,
    payload: FinanceStartRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*FINANCE_ROLES)),
) -> Claim:
    """Move an approved claim into the finance queue."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.start_finance_review(
        db,
        claim,
        current_user,
        payload.comment if payload else None,
    )


@router.post(
    "/{claim_id}/finance-decision",
    response_model=ClaimDetail,
    summary="Финансовое согласование суммы и типа оплаты (financier)",
)
def finance_decision(
    claim_id: int,
    payload: FinanceDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*FINANCE_ROLES)),
) -> Claim:
    """Approve the amount and reimbursement type or reject the claim."""
    claim = claim_service.get_claim(db, claim_id)
    return claim_service.finance_decision(db, claim, current_user, payload)


@router.post(
    "/{claim_id}/comments",
    response_model=ClaimDetail,
    summary="Добавить комментарий в историю заявки",
)
def add_comment(
    claim_id: int,
    payload: MessageResponse,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Claim:
    """Append a comment to the claim audit trail."""
    claim = claim_service.get_claim_for_user(db, claim_id, current_user)
    return claim_service.add_comment(db, claim, current_user, payload.detail)


@router.post(
    "/{claim_id}/files",
    response_model=ClaimFileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить документ к заявке",
)
async def upload_file(
    claim_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Claim:
    """Store a PDF/JPG/PNG document attached to the claim."""
    claim = claim_service.get_claim_for_user(db, claim_id, current_user)
    if current_user.role is RoleCode.PATIENT and claim.author_id != current_user.id:
        raise PermissionDeniedError("Нет доступа к этой заявке")
    data = await file.read()
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise FileTooLargeError(f"Файл больше {settings.max_upload_size_mb} МБ")
    if not data:
        raise FileValidationError("Файл пуст")
    return file_service.save_claim_file(
        db,
        claim,
        current_user,
        original_name=file.filename or "document",
        content_type=file.content_type,
        data=data,
    )


@router.get(
    "/{claim_id}/files/{file_id}/download",
    summary="Скачать документ заявки",
)
def download_file(
    claim_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """Download a claim document if the user may read the claim."""
    claim = claim_service.get_claim_for_user(db, claim_id, current_user)
    record = file_service.get_file(db, claim, file_id)
    return FileResponse(
        file_service.resolve_path(record),
        media_type=record.content_type,
        filename=record.original_name,
    )


@router.delete(
    "/{claim_id}/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить документ заявки (автор или admin)",
)
def delete_file(
    claim_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Remove a claim document."""
    claim = claim_service.get_claim_for_user(db, claim_id, current_user)
    if current_user.role is not RoleCode.ADMIN and claim.author_id != current_user.id:
        raise PermissionDeniedError("Удалить документ может автор или администратор")
    record = file_service.get_file(db, claim, file_id)
    file_service.delete_file(db, claim, record)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
