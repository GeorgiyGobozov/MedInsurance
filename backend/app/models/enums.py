"""Shared enumerations for the domain model."""

from __future__ import annotations

from enum import Enum


class RoleCode(str, Enum):
    """Roles supported by the RBAC model (five roles, Sprint 1)."""

    PATIENT = "patient"
    OPERATOR = "operator"
    DOCTOR = "doctor"
    FINANCIER = "financier"
    ADMIN = "admin"


class ClaimStatus(str, Enum):
    """Claim lifecycle.

    The path is ``DRAFT → SUBMITTED → POLICY_CHECK_OK → MEDICAL_REVIEW → APPROVED``
    followed by the finance branch ``FINANCE_REVIEW → FINANCE_APPROVED → PAID``.
    ``REJECTED`` is a terminal state reachable after the policy or medical review and
    after the finance review.
    """

    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    POLICY_CHECK_OK = "POLICY_CHECK_OK"
    MEDICAL_REVIEW = "MEDICAL_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FINANCE_REVIEW = "FINANCE_REVIEW"
    FINANCE_APPROVED = "FINANCE_APPROVED"
    PAID = "PAID"


class PolicyStatus(str, Enum):
    """Policy validity state."""

    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    BLOCKED = "BLOCKED"


class PaymentType(str, Enum):
    """Medical services reimbursement type (Sprint 3, model stub created in Sprint 1)."""

    ADVANCE = "ADVANCE"
    ACTUAL = "ACTUAL"


class PaymentStatus(str, Enum):
    """Payment lifecycle (Sprint 3 stub)."""

    PLANNED = "PLANNED"
    SENT = "SENT"
    PAID = "PAID"
    CANCELED = "CANCELED"


class RegistryStatus(str, Enum):
    """Payment registry lifecycle (Sprint 3 stub)."""

    DRAFT = "DRAFT"
    SENT = "SENT"
    PAID = "PAID"


class ClaimHistoryAction(str, Enum):
    """Kind of event stored in ``claim_status_history``."""

    STATUS_CHANGE = "STATUS_CHANGE"
    CREATED = "CREATED"
    UPDATED = "UPDATED"
    COMMENT = "COMMENT"
