"""Claim schemas, including review, document and finance payloads."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import ClaimHistoryAction, ClaimStatus, PaymentType
from app.schemas.policy import PolicyRead
from app.schemas.user import UserShort


class ClaimBase(BaseModel):
    """Editable claim attributes available to the patient."""

    policy_id: int | None = Field(default=None, gt=0, description="Полис застрахованного")
    medical_organization_id: int | None = Field(default=None, gt=0)
    service_description: str | None = Field(default=None, max_length=4000)
    diagnosis: str | None = Field(default=None, max_length=500)
    requested_amount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    comment: str | None = Field(default=None, max_length=4000)

    @field_validator("service_description", "diagnosis", "comment")
    @classmethod
    def _strip_optional_text(cls, value: str | None) -> str | None:
        """Trim optional free-form text and turn blank strings into ``None``."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ClaimCreate(ClaimBase):
    """Draft creation payload; every field except the author is optional."""


class ClaimUpdate(ClaimBase):
    """Partial draft update; the status is never editable through this schema."""


class MedicalOrganizationShort(BaseModel):
    """Medical organization embedded in a claim card."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    inn: str | None = None
    address: str | None = None
    contact_email: str | None = None


class ClaimRead(ClaimBase):
    """Claim representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    status: ClaimStatus
    author_id: int
    author: UserShort | None = None
    policy: PolicyRead | None = None
    medical_organization: MedicalOrganizationShort | None = None
    payment_type: PaymentType | None = None
    approved_amount: Decimal | None = None
    assigned_operator_id: int | None = None
    assigned_doctor_id: int | None = None
    submitted_at: datetime | None = None
    policy_checked_at: datetime | None = None
    medical_decision_at: datetime | None = None
    financed_at: datetime | None = None
    paid_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ClaimHistoryRead(BaseModel):
    """Single audit log record of a claim."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    user_id: int | None = None
    from_status: ClaimStatus | None = None
    to_status: ClaimStatus
    action: ClaimHistoryAction
    comment: str | None = None
    created_at: datetime


class ClaimFileRead(BaseModel):
    """Uploaded document attached to a claim."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    original_name: str
    content_type: str
    size_bytes: int
    uploaded_by_id: int
    uploaded_by: UserShort | None = None
    created_at: datetime


class ClaimDetail(ClaimRead):
    """Claim with nested policy, author, documents and audit trail."""

    policy_check_comment: str | None = None
    medical_comment: str | None = None
    finance_comment: str | None = None
    history: list[ClaimHistoryRead] = Field(default_factory=list)
    files: list[ClaimFileRead] = Field(default_factory=list)


class PolicyCheckRequest(BaseModel):
    """Operator decision about the policy.

    ``approved`` confirms the policy; otherwise the claim is rejected and ``comment`` is
    mandatory so the patient understands the reason.
    """

    approved: bool
    comment: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def _require_reject_reason(self) -> "PolicyCheckRequest":
        if not self.approved and not (self.comment or "").strip():
            raise ValueError("При отклонении заявки по полису укажите причину")
        return self


class MedicalDecisionRequest(BaseModel):
    """Medical expert decision."""

    decision: Literal["APPROVED", "REJECTED"]
    comment: str | None = Field(default=None, max_length=4000)
    approved_amount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def _require_reject_comment(self) -> "MedicalDecisionRequest":
        if self.decision == "REJECTED" and not (self.comment or "").strip():
            raise ValueError("При отклонении заявки укажите медицинское обоснование")
        return self


class FinanceStartRequest(BaseModel):
    """Optional note when the financier takes the claim into work."""

    comment: str | None = Field(default=None, max_length=4000)


class FinanceDecisionRequest(BaseModel):
    """Finance approval or rejection.

    ``payment_type`` and ``approved_amount`` are required for approval; the amount is
    checked against the remaining policy limit in the service layer.
    """

    decision: Literal["APPROVED", "REJECTED"]
    payment_type: PaymentType | None = None
    approved_amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    comment: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def _validate_approval(self) -> "FinanceDecisionRequest":
        if self.decision == "APPROVED":
            if self.payment_type is None:
                raise ValueError("Выберите тип оплаты: авансовая или фактовая")
            if self.approved_amount is None:
                raise ValueError("Укажите сумму к оплате")
        if self.decision == "REJECTED" and not (self.comment or "").strip():
            raise ValueError("При отклонении заявки укажите причину")
        return self
