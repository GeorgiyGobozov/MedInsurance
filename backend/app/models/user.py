"""User and role reference models."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, enum_check, enum_type
from app.models.enums import RoleCode

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.models.claim import Claim
    from app.models.notification import Notification
    from app.models.policy import Policy


class Role(Base):
    """Reference table with the five RBAC roles.

    The authoritative role of a user is stored in ``users.role``; this table carries the
    human readable titles so the UI and Swagger can render them without hardcoding strings.
    """

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Role {self.code}>"


class User(TimestampMixin, Base):
    """Account of an insured person or an insurance company employee."""

    __tablename__ = "users"
    __table_args__ = (enum_check("role", RoleCode),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleCode] = mapped_column(
        enum_type(RoleCode, length=20),
        default=RoleCode.PATIENT,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    policies: Mapped[list["Policy"]] = relationship(
        back_populates="patient",
        foreign_keys="Policy.patient_id",
    )
    claims: Mapped[list["Claim"]] = relationship(
        back_populates="author",
        foreign_keys="Claim.author_id",
    )
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<User {self.email} ({self.role.value})>"


class MedicalOrganization(TimestampMixin, Base):
    """Medical organization that provides services under a ДМС program.

    Sprint 1 creates the table as a stub for the payment block (Sprint 3).
    """

    __tablename__ = "medical_organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    inn: Mapped[str | None] = mapped_column(String(12), unique=True, nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<MedicalOrganization {self.name}>"


__all__ = ["MedicalOrganization", "Role", "User"]
