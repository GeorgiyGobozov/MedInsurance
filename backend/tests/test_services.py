"""Unit tests for domain services and value objects (boundaries and edge cases)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.models.enums import ClaimStatus, PolicyStatus
from app.models.policy import Policy
from app.services.claim_service import build_claim_number, can_view_claim


def _policy(**overrides: object) -> Policy:
    """Build an unsaved policy with sensible defaults."""
    today = date(2026, 6, 15)
    defaults: dict[str, object] = {
        "number": "POL-UNIT-1",
        "patient_id": 1,
        "program_name": "ДМС Стандарт",
        "insurance_company": "MedInsurance",
        "valid_from": today - timedelta(days=10),
        "valid_to": today + timedelta(days=10),
        "coverage_limit": Decimal("100000.00"),
        "used_amount": Decimal("25000.00"),
        "status": PolicyStatus.ACTIVE,
    }
    defaults.update(overrides)
    policy = Policy(**defaults)
    return policy


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 6, 5), True),   # first day of the term
        (date(2026, 6, 15), True),  # inside the term
        (date(2026, 6, 25), True),  # last day of the term
        (date(2026, 6, 4), False),  # one day before
        (date(2026, 6, 26), False),  # one day after
    ],
)
def test_policy_validity_boundaries(day: date, expected: bool) -> None:
    assert _policy().is_valid_on(day) is expected


@pytest.mark.parametrize("status", [PolicyStatus.EXPIRED, PolicyStatus.BLOCKED])
def test_policy_is_invalid_when_status_is_not_active(status: PolicyStatus) -> None:
    policy = _policy(status=status)

    assert policy.is_valid_on(date(2026, 6, 15)) is False


def test_policy_is_invalid_when_soft_deleted() -> None:
    policy = _policy(deleted_at=datetime.now(timezone.utc))

    assert policy.is_valid_on(date(2026, 6, 15)) is False


def test_remaining_limit() -> None:
    assert _policy().remaining_limit == Decimal("75000.00")


def test_remaining_limit_can_be_zero() -> None:
    policy = _policy(used_amount=Decimal("100000.00"), coverage_limit=Decimal("100000.00"))

    assert policy.remaining_limit == Decimal("0.00")


def test_build_claim_number_uses_year_and_zero_padded_id() -> None:
    number = build_claim_number(42, datetime(2026, 3, 1, tzinfo=timezone.utc))

    assert number == "CLM-2026-000042"


def test_build_claim_number_defaults_to_current_year() -> None:
    number = build_claim_number(7)

    assert number.startswith(f"CLM-{datetime.now(timezone.utc).year}-")
    assert number.endswith("000007")


def test_build_claim_number_handles_large_ids() -> None:
    assert build_claim_number(1234567, datetime(2026, 1, 1, tzinfo=timezone.utc)) == "CLM-2026-1234567"


class _StubUser:
    """Minimal user stand-in for access-rule unit tests."""

    def __init__(self, user_id: int, role) -> None:
        self.id = user_id
        self.role = role


class _StubClaim:
    """Minimal claim stand-in for access-rule unit tests."""

    def __init__(self, author_id: int) -> None:
        self.author_id = author_id
        self.status = ClaimStatus.DRAFT


@pytest.mark.parametrize(
    ("user_id", "role", "expected"),
    [
        (1, "patient", True),
        (2, "patient", False),
        (2, "operator", True),
        (2, "doctor", True),
        (2, "admin", True),
        (2, "financier", True),
    ],
)
def test_can_view_claim_matrix(user_id: int, role: str, expected: bool) -> None:
    from app.models.enums import RoleCode

    user = _StubUser(user_id, RoleCode(role))
    claim = _StubClaim(author_id=1)

    assert can_view_claim(user, claim) is expected
