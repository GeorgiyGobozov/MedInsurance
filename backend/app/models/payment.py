"""Payment stubs reserved for Sprint 3.

The models are created in Sprint 1 on purpose: the project risk register lists
"перегрузка Спринта 3 финансовой логикой" as a high risk and mitigates it by designing the
payment entities up front.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, enum_check, enum_type
from app.models.enums import PaymentStatus, PaymentType, RegistryStatus

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.models.claim import Claim
    from app.models.user import MedicalOrganization, User


class PaymentRegistry(TimestampMixin, Base):
    """Registry of payments grouped by medical organization and period."""

    __tablename__ = "payment_registry"
    __table_args__ = (
        CheckConstraint("period_end >= period_start", name="period_order"),
        CheckConstraint("total_amount >= 0", name="total_non_negative"),
        enum_check("payment_type", PaymentType),
        enum_check("status", RegistryStatus),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    medical_organization_id: Mapped[int] = mapped_column(
        ForeignKey("medical_organizations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    payment_type: Mapped[PaymentType] = mapped_column(
        enum_type(PaymentType, length=20),
        nullable=False,
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[RegistryStatus] = mapped_column(
        enum_type(RegistryStatus, length=20),
        default=RegistryStatus.DRAFT,
        nullable=False,
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0",
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    medical_organization: Mapped["MedicalOrganization"] = relationship()
    created_by: Mapped["User | None"] = relationship(foreign_keys=[created_by_id])
    payments: Mapped[list["Payment"]] = relationship(back_populates="registry")


class Payment(TimestampMixin, Base):
    """Single payment for a claim: advance or actual reimbursement."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="amount_non_negative"),
        enum_check("payment_type", PaymentType),
        enum_check("status", PaymentStatus),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    registry_id: Mapped[int | None] = mapped_column(
        ForeignKey("payment_registry.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    payment_type: Mapped[PaymentType] = mapped_column(
        enum_type(PaymentType, length=20),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[PaymentStatus] = mapped_column(
        enum_type(PaymentStatus, length=20),
        default=PaymentStatus.PLANNED,
        nullable=False,
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    claim: Mapped["Claim"] = relationship(back_populates="payments")
    registry: Mapped["PaymentRegistry | None"] = relationship(back_populates="payments")

    @property
    def claim_number(self) -> str | None:
        """Business number of the related claim."""
        return self.claim.number if self.claim is not None else None

    @property
    def patient_name(self) -> str | None:
        """Full name of the insured person related to the claim."""
        return self.claim.author.full_name if self.claim is not None and self.claim.author else None
