"""User and authentication schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import BCRYPT_MAX_BYTES
from app.models.enums import RoleCode

MIN_PASSWORD_LENGTH = 8


class UserBase(BaseModel):
    """Fields shared by user request and response schemas."""

    email: EmailStr = Field(max_length=255, description="Unique login email")
    full_name: str = Field(min_length=2, max_length=255, description="ФИО пользователя")

    @field_validator("full_name")
    @classmethod
    def _normalise_full_name(cls, value: str) -> str:
        """Trim outer whitespace and collapse inner double spaces."""
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("ФИО должно содержать минимум 2 символа")
        return cleaned


class UserCreate(UserBase):
    """Registration payload."""

    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)
    role: RoleCode = Field(
        default=RoleCode.PATIENT,
        description="Role of the new account (see README security note for the MVP)",
    )

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        """Enforce the password policy: length, a letter and a digit, bcrypt byte limit."""
        if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
            raise ValueError(f"Пароль не должен превышать {BCRYPT_MAX_BYTES} байт")
        if not any(character.isalpha() for character in value):
            raise ValueError("Пароль должен содержать хотя бы одну букву")
        if not any(character.isdigit() for character in value):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
        return value


class UserRead(UserBase):
    """Public representation of a user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role: RoleCode
    is_active: bool
    created_at: datetime


class UserShort(BaseModel):
    """Compact user card used inside nested responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = Field(default="bearer")
    expires_in: int = Field(description="Token lifetime in seconds")
    user: UserRead


class TokenPayload(BaseModel):
    """Decoded JWT payload (used by tests and debug tooling)."""

    sub: str
    role: RoleCode
    exp: int
    iat: int
    type: str = "access"
