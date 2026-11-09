"""Analytics and dashboard schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import ClaimStatus


class StatusCount(BaseModel):
    """Number of claims in one status."""

    status: ClaimStatus
    count: int


class ProgramSummary(BaseModel):
    """Aggregates grouped by ДМС program."""

    program: str
    claims: int
    approved_amount: Decimal


class RecentClaim(BaseModel):
    """Compact row for the dashboard feed."""

    id: int
    number: str
    status: ClaimStatus
    patient_name: str | None = None
    service_description: str | None = None
    created_at: datetime


class DashboardSummary(BaseModel):
    """KPI block returned by ``GET /reports/summary``."""

    total_claims: int
    active_claims: int
    paid_claims: int
    rejected_claims: int
    approved_amount: Decimal
    paid_amount: Decimal
    average_review_hours: float | None = None
    by_status: list[StatusCount] = Field(default_factory=list)
    by_program: list[ProgramSummary] = Field(default_factory=list)
    recent_claims: list[RecentClaim] = Field(default_factory=list)
