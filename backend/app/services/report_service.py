"""Dashboard and reporting aggregates."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.claim import Claim
from app.models.enums import ClaimStatus
from app.models.policy import Policy
from app.schemas.report import (
    DashboardSummary,
    ProgramSummary,
    RecentClaim,
    StatusCount,
)

ACTIVE_STATUSES: tuple[ClaimStatus, ...] = (
    ClaimStatus.SUBMITTED,
    ClaimStatus.POLICY_CHECK_OK,
    ClaimStatus.MEDICAL_REVIEW,
    ClaimStatus.APPROVED,
    ClaimStatus.FINANCE_REVIEW,
    ClaimStatus.FINANCE_APPROVED,
)


def build_summary(db: Session) -> DashboardSummary:
    """Compute the KPI block shown on the dashboard.

    Args:
        db: Database session.

    Returns:
        Aggregated claim metrics.
    """
    total_claims = db.scalar(select(func.count(Claim.id))) or 0
    active_claims = (
        db.scalar(select(func.count(Claim.id)).where(Claim.status.in_(ACTIVE_STATUSES))) or 0
    )
    paid_claims = (
        db.scalar(select(func.count(Claim.id)).where(Claim.status == ClaimStatus.PAID)) or 0
    )
    rejected_claims = (
        db.scalar(select(func.count(Claim.id)).where(Claim.status == ClaimStatus.REJECTED)) or 0
    )

    approved_amount = db.scalar(
        select(func.coalesce(func.sum(Claim.approved_amount), 0)).where(
            Claim.status.in_((ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID))
        )
    ) or Decimal("0.00")
    paid_amount = db.scalar(
        select(func.coalesce(func.sum(Claim.approved_amount), 0)).where(
            Claim.status == ClaimStatus.PAID
        )
    ) or Decimal("0.00")

    status_rows = db.execute(
        select(Claim.status, func.count(Claim.id)).group_by(Claim.status)
    ).all()
    by_status = [StatusCount(status=status, count=count) for status, count in status_rows]

    program_rows = db.execute(
        select(
            Policy.program_name,
            func.count(Claim.id),
            func.coalesce(func.sum(Claim.approved_amount), 0),
        )
        .join(Claim, Claim.policy_id == Policy.id)
        .group_by(Policy.program_name)
        .order_by(func.count(Claim.id).desc())
    ).all()
    by_program = [
        ProgramSummary(program=program, claims=count, approved_amount=amount)
        for program, count, amount in program_rows
    ]

    # Average handling time from submission to the medical decision; SQL date arithmetic
    # differs between PostgreSQL and SQLite, so the small set is reduced in Python.
    reviewed = db.scalars(
        select(Claim).where(
            Claim.submitted_at.is_not(None),
            Claim.medical_decision_at.is_not(None),
        )
    ).all()
    durations = [
        (claim.medical_decision_at - claim.submitted_at).total_seconds() / 3600
        for claim in reviewed
        if claim.medical_decision_at is not None and claim.submitted_at is not None
    ]
    average_review_hours = round(sum(durations) / len(durations), 1) if durations else None

    recent = db.scalars(
        select(Claim)
        .options(selectinload(Claim.author))
        .order_by(Claim.id.desc())
        .limit(8)
    ).all()
    recent_claims = [
        RecentClaim(
            id=claim.id,
            number=claim.number,
            status=claim.status,
            patient_name=claim.author.full_name if claim.author else None,
            service_description=claim.service_description,
            created_at=claim.created_at,
        )
        for claim in recent
    ]

    return DashboardSummary(
        total_claims=total_claims,
        active_claims=active_claims,
        paid_claims=paid_claims,
        rejected_claims=rejected_claims,
        approved_amount=Decimal(approved_amount),
        paid_amount=Decimal(paid_amount),
        average_review_hours=average_review_hours,
        by_status=by_status,
        by_program=by_program,
        recent_claims=recent_claims,
    )
