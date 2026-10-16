"""ДМС policy model."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, enum_check, enum_type
from app.models.enums import PolicyStatus

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.models.claim import Claim
    from app.models.user import User


class Policy(TimestampMixin, Base):
    """Voluntary medical insurance policy issued to a patient.

    ``used_amount`` is kept in sync by the sprint that starts paying for services; in
    Sprint 1 it is only displayed, because payments belong to Sprint 3.
    """

    __tablename__ = "policies"
    __table_args__ = (
        CheckConstraint("valid_to >= valid_from", name="valid_period_order"),
        CheckConstraint("coverage_limit >= 0", name="coverage_limit_non_negative"),
        CheckConstraint("used_amount >= 0", name="used_amount_non_negative"),
        enum_check("status", PolicyStatus),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    program_name: Mapped[str] = mapped_column(String(150), nullable=False)
    insurance_company: Mapped[str] = mapped_column(String(150), nullable=False, default="MedInsurance")
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date] = mapped_column(Date, nullable=False)
    coverage_limit: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    used_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0",
    )
    status: Mapped[PolicyStatus] = mapped_column(
        enum_type(PolicyStatus, length=20),
        default=PolicyStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    patient: Mapped["User"] = relationship(back_populates="policies", foreign_keys=[patient_id])
    claims: Mapped[list["Claim"]] = relationship(back_populates="policy")

    @property
    def is_deleted(self) -> bool:
        """Return ``True`` when the policy was soft deleted."""
        return self.deleted_at is not None

    @property
    def remaining_limit(self) -> Decimal:
        """Return the coverage amount that is still available."""
        return Decimal(self.coverage_limit) - Decimal(self.used_amount)

    def is_valid_on(self, moment: date) -> bool:
        """Check whether the policy covers the given date.

        Args:
            moment: Date to test.

        Returns:
            ``True`` when the policy is active, not deleted and the date is inside the term.
        """
        return (
            self.status is PolicyStatus.ACTIVE
            and not self.is_deleted
            and self.valid_from <= moment <= self.valid_to
        )

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Policy {self.number} ({self.status.value})>"
