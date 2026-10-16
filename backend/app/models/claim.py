"""Claim (insurance case application), its status history and attached files."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, enum_check, enum_type
from app.models.enums import ClaimHistoryAction, ClaimStatus, PaymentType

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.models.notification import Notification
    from app.models.payment import Payment
    from app.models.policy import Policy
    from app.models.user import MedicalOrganization, User


class Claim(TimestampMixin, Base):
    """Application for medical services under a ДМС policy.

    The row carries the full review trail: who checked the policy, who performed the
    medical review, the approved amount and the chosen reimbursement type. Files and
    notifications are related through their own tables.
    """

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("requested_amount IS NULL OR requested_amount >= 0", name="amount_non_negative"),
        enum_check("status", ClaimStatus),
        enum_check("payment_type", PaymentType, nullable=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    policy_id: Mapped[int | None] = mapped_column(
        ForeignKey("policies.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    medical_organization_id: Mapped[int | None] = mapped_column(
        ForeignKey("medical_organizations.id", ondelete="SET NULL"),
        nullable=True,
    )
    service_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    diagnosis: Mapped[str | None] = mapped_column(String(500), nullable=True)
    requested_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    payment_type: Mapped[PaymentType | None] = mapped_column(
        enum_type(PaymentType, length=20),
        nullable=True,
    )
    status: Mapped[ClaimStatus] = mapped_column(
        enum_type(ClaimStatus, length=20),
        default=ClaimStatus.DRAFT,
        nullable=False,
        index=True,
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assigned_operator_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_doctor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    policy_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    policy_check_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    medical_decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    medical_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    finance_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    financed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    author: Mapped["User"] = relationship(back_populates="claims", foreign_keys=[author_id])
    policy: Mapped["Policy | None"] = relationship(back_populates="claims")
    medical_organization: Mapped["MedicalOrganization | None"] = relationship()
    assigned_operator: Mapped["User | None"] = relationship(foreign_keys=[assigned_operator_id])
    assigned_doctor: Mapped["User | None"] = relationship(foreign_keys=[assigned_doctor_id])
    history: Mapped[list["ClaimStatusHistory"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        order_by="ClaimStatusHistory.created_at",
    )
    files: Mapped[list["ClaimFile"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
    )
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
    )
    payments: Mapped[list["Payment"]] = relationship(back_populates="claim")

    @property
    def is_editable(self) -> bool:
        """Return ``True`` while the claim is still a draft."""
        return self.status is ClaimStatus.DRAFT

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Claim {self.number} ({self.status.value})>"


class ClaimStatusHistory(Base):
    """Append-only audit log of claim changes."""

    __tablename__ = "claim_status_history"
    __table_args__ = (
        enum_check("from_status", ClaimStatus, nullable=True),
        enum_check("to_status", ClaimStatus),
        enum_check("action", ClaimHistoryAction),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    from_status: Mapped[ClaimStatus | None] = mapped_column(
        enum_type(ClaimStatus, length=20),
        nullable=True,
    )
    to_status: Mapped[ClaimStatus] = mapped_column(
        enum_type(ClaimStatus, length=20),
        nullable=False,
    )
    action: Mapped[ClaimHistoryAction] = mapped_column(
        enum_type(ClaimHistoryAction, length=20),
        default=ClaimHistoryAction.STATUS_CHANGE,
        nullable=False,
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    claim: Mapped["Claim"] = relationship(back_populates="history")
    user: Mapped["User | None"] = relationship(foreign_keys=[user_id])


class ClaimFile(TimestampMixin, Base):
    """Uploaded document attached to a claim (upload endpoint arrives in Sprint 2)."""

    __tablename__ = "claim_files"
    __table_args__ = (
        CheckConstraint("size_bytes > 0", name="size_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    claim: Mapped["Claim"] = relationship(back_populates="files")
    uploaded_by: Mapped["User"] = relationship(foreign_keys=[uploaded_by_id])
