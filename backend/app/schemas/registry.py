"""Payment registry and payment schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import PaymentStatus, PaymentType, RegistryStatus
from app.schemas.claim import MedicalOrganizationShort
from app.schemas.user import UserShort


class PaymentRead(BaseModel):
    """Payment line of a registry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    claim_number: str | None = None
    patient_name: str | None = None
    registry_id: int | None = None
    payment_type: PaymentType
    amount: Decimal
    status: PaymentStatus
    paid_at: datetime | None = None
    comment: str | None = None


class RegistryCreate(BaseModel):
    """Build a registry from approved claims of one medical organization."""

    medical_organization_id: int = Field(gt=0)
    payment_type: PaymentType
    period_start: date
    period_end: date
    comment: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _check_period(self) -> "RegistryCreate":
        if self.period_end < self.period_start:
            raise ValueError("Дата окончания периода не может быть раньше даты начала")
        return self


class RegistryRead(BaseModel):
    """Registry with nested organization, author and payment lines."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    medical_organization_id: int
    medical_organization: MedicalOrganizationShort | None = None
    payment_type: PaymentType
    period_start: date
    period_end: date
    status: RegistryStatus
    total_amount: Decimal
    comment: str | None = None
    created_by: UserShort | None = None
    created_at: datetime
    updated_at: datetime
    payments: list[PaymentRead] = Field(default_factory=list)
