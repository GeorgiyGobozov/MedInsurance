"""Policy schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import PolicyStatus
from app.schemas.user import UserShort


class PolicyBase(BaseModel):
    """Editable policy attributes."""

    number: str = Field(min_length=3, max_length=32, description="Номер полиса")
    program_name: str = Field(min_length=2, max_length=150, description="Программа ДМС")
    insurance_company: str = Field(default="MedInsurance", max_length=150)
    valid_from: date = Field(description="Дата начала действия")
    valid_to: date = Field(description="Дата окончания действия")
    coverage_limit: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    status: PolicyStatus = PolicyStatus.ACTIVE
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("number")
    @classmethod
    def _normalise_number(cls, value: str) -> str:
        """Trim the policy number and reject whitespace inside it."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Номер полиса не может быть пустым")
        if " " in cleaned:
            raise ValueError("Номер полиса не должен содержать пробелы")
        return cleaned.upper()

    @field_validator("program_name", "insurance_company")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        """Trim textual fields."""
        return value.strip()

    @model_validator(mode="after")
    def _check_period(self) -> "PolicyBase":
        """Ensure the policy end date is not before the start date."""
        if self.valid_to < self.valid_from:
            raise ValueError("Дата окончания полиса не может быть раньше даты начала")
        return self


class PolicyCreate(PolicyBase):
    """Policy creation payload (admin only)."""

    patient_id: int = Field(gt=0, description="Identifier of the insured patient")


class PolicyUpdate(BaseModel):
    """Partial policy update; omitted fields stay unchanged."""

    number: str | None = Field(default=None, min_length=3, max_length=32)
    patient_id: int | None = Field(default=None, gt=0)
    program_name: str | None = Field(default=None, min_length=2, max_length=150)
    insurance_company: str | None = Field(default=None, max_length=150)
    valid_from: date | None = None
    valid_to: date | None = None
    coverage_limit: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    status: PolicyStatus | None = None
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("number")
    @classmethod
    def _normalise_number(cls, value: str | None) -> str | None:
        """Apply the same number normalisation as on creation."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Номер полиса не может быть пустым")
        if " " in cleaned:
            raise ValueError("Номер полиса не должен содержать пробелы")
        return cleaned.upper()


class PolicyRead(PolicyBase):
    """Policy representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    patient: UserShort | None = None
    used_amount: Decimal
    remaining_limit: Decimal
    created_at: datetime
    updated_at: datetime
