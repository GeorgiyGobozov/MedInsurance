"""Tests for the five-role access model (US 1.3)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.exceptions import PermissionDeniedError
from app.models.enums import RoleCode
from app.models.user import User


@pytest.fixture()
def policy_payload(db_session: Session, make_user) -> dict[str, object]:
    """Build a valid policy creation payload backed by a real patient."""
    patient = make_user("policy-owner@example.com")
    return {
        "number": "POL-RBAC-1",
        "patient_id": patient.id,
        "program_name": "ДМС Базовый",
        "valid_from": "2026-01-01",
        "valid_to": "2026-12-31",
        "coverage_limit": "100000.00",
    }


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (RoleCode.ADMIN, 200),
        (RoleCode.OPERATOR, 200),
        (RoleCode.DOCTOR, 403),
        (RoleCode.FINANCIER, 403),
        (RoleCode.PATIENT, 403),
    ],
)
def test_policy_read_access_by_role(
    client: TestClient,
    make_user,
    auth_headers,
    role: RoleCode,
    expected_status: int,
) -> None:
    make_user(f"{role.value}@example.com", role=role)

    response = client.get("/policies", headers=auth_headers(f"{role.value}@example.com"))

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (RoleCode.ADMIN, 201),
        (RoleCode.OPERATOR, 403),
        (RoleCode.DOCTOR, 403),
        (RoleCode.FINANCIER, 403),
        (RoleCode.PATIENT, 403),
    ],
)
def test_policy_write_access_by_role(
    client: TestClient,
    make_user,
    auth_headers,
    policy_payload: dict[str, object],
    role: RoleCode,
    expected_status: int,
) -> None:
    make_user(f"writer-{role.value}@example.com", role=role)

    response = client.post(
        "/policies",
        json=policy_payload,
        headers=auth_headers(f"writer-{role.value}@example.com"),
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize("role", [RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER, RoleCode.ADMIN])
def test_claim_creation_is_patient_only(
    client: TestClient,
    make_user,
    auth_headers,
    role: RoleCode,
) -> None:
    make_user(f"claim-{role.value}@example.com", role=role)

    response = client.post(
        "/claims",
        json={},
        headers=auth_headers(f"claim-{role.value}@example.com"),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_anonymous_access_is_rejected(client: TestClient) -> None:
    assert client.get("/policies").status_code == 401
    assert client.get("/claims").status_code == 401
    assert client.post("/claims", json={}).status_code == 401


def test_require_role_dependency_allows_listed_role(make_user) -> None:
    doctor = make_user("dep-doctor@example.com", role=RoleCode.DOCTOR)
    dependency = require_role(RoleCode.DOCTOR, RoleCode.ADMIN)

    assert dependency(current_user=doctor) is doctor


def test_require_role_dependency_denies_other_roles(make_user) -> None:
    patient = make_user("dep-patient@example.com", role=RoleCode.PATIENT)
    dependency = require_role(RoleCode.DOCTOR)

    with pytest.raises(PermissionDeniedError) as exc_info:
        dependency(current_user=patient)

    assert exc_info.value.status_code == 403
    assert "doctor" in exc_info.value.message


def test_require_role_rejects_empty_role_list() -> None:
    with pytest.raises(ValueError):
        require_role()


def test_all_five_roles_exist() -> None:
    assert {role.value for role in RoleCode} == {
        "patient",
        "operator",
        "doctor",
        "financier",
        "admin",
    }
