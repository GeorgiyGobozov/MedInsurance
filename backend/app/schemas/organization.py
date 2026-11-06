"""Medical organization schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class MedicalOrganizationBase(BaseModel):
    """Editable attributes of a medical organization."""

    name: str = Field(min_length=2, max_length=255)
    inn: str | None = Field(default=None, max_length=12)
    address: str | None = Field(default=None, max_length=500)
    contact_email: EmailStr | None = None
    is_active: bool = True

    @field_validator("name", "address")
    @classmethod
    def _strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("inn")
    @classmethod
    def _validate_inn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if cleaned and (not cleaned.isdigit() or len(cleaned) not in {10, 12}):
            raise ValueError("ИНН должен содержать 10 или 12 цифр")
        return cleaned or None


class MedicalOrganizationCreate(MedicalOrganizationBase):
    """Creation payload."""


class MedicalOrganizationRead(MedicalOrganizationBase):
    """Medical organization returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
