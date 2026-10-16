"""Model package: importing it registers every table on ``Base.metadata``.

Alembic autogenerate and ``Base.metadata.create_all`` rely on this side effect.
"""

from __future__ import annotations

from app.models.claim import Claim, ClaimFile, ClaimStatusHistory
from app.models.notification import Notification
from app.models.enums import (
    ClaimHistoryAction,
    ClaimStatus,
    PaymentStatus,
    PaymentType,
    PolicyStatus,
    RegistryStatus,
    RoleCode,
)
from app.models.payment import Payment, PaymentRegistry
from app.models.policy import Policy
from app.models.user import MedicalOrganization, Role, User

__all__ = [
    "Claim",
    "ClaimFile",
    "ClaimHistoryAction",
    "ClaimStatus",
    "ClaimStatusHistory",
    "MedicalOrganization",
    "Notification",
    "Payment",
    "PaymentRegistry",
    "PaymentStatus",
    "PaymentType",
    "Policy",
    "PolicyStatus",
    "RegistryStatus",
    "Role",
    "RoleCode",
    "User",
]
