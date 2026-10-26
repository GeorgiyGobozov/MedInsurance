"""Tests for the policy catalogue: CRUD, pagination, filters and soft delete (US 1.5)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import PolicyStatus, RoleCode
from app.models.policy import Policy


@pytest.fixture()
def admin_headers(make_user, auth_headers) -> dict[str, str]:
    """Authorization headers of an administrator."""
    make_user("admin@policies.example.com", role=RoleCode.ADMIN)
    return auth_headers("admin@policies.example.com")


@pytest.fixture()
def patient(make_user):
    """Insured patient used as the policy owner."""
    return make_user("insured@policies.example.com", full_name="Смирнова Анна Павловна")


def _payload(patient_id: int, **overrides: object) -> dict[str, object]:
    """Build a valid policy creation payload."""
    payload: dict[str, object] = {
        "number": "POL-000001",
        "patient_id": patient_id,
        "program_name": "ДМС Стандарт",
        "insurance_company": "MedInsurance",
        "valid_from": "2026-01-01",
        "valid_to": "2026-12-31",
        "coverage_limit": "500000.00",
        "status": "ACTIVE",
    }
    payload.update(overrides)
    return payload


def test_create_policy(client: TestClient, admin_headers, patient) -> None:
    response = client.post("/policies", json=_payload(patient.id), headers=admin_headers)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["number"] == "POL-000001"
    assert body["patient"]["full_name"] == "Смирнова Анна Павловна"
    assert body["used_amount"] == "0.00"
    assert body["remaining_limit"] == "500000.00"
    assert body["status"] == "ACTIVE"


def test_create_policy_normalises_number(client: TestClient, admin_headers, patient) -> None:
    response = client.post(
        "/policies",
        json=_payload(patient.id, number="  pol-abc-7 "),
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["number"] == "POL-ABC-7"


def test_create_policy_for_non_patient_is_rejected(
    client: TestClient,
    admin_headers,
    make_user,
) -> None:
    doctor = make_user("doctor@policies.example.com", role=RoleCode.DOCTOR)

    response = client.post("/policies", json=_payload(doctor.id), headers=admin_headers)

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_patient"


def test_create_policy_for_unknown_patient(client: TestClient, admin_headers) -> None:
    response = client.post("/policies", json=_payload(999999), headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_create_policy_duplicate_number(client: TestClient, admin_headers, patient) -> None:
    assert client.post("/policies", json=_payload(patient.id), headers=admin_headers).status_code == 201

    response = client.post(
        "/policies",
        json=_payload(patient.id, number="pol-000001"),
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "policy_number_exists"


@pytest.mark.parametrize(
    "overrides",
    [
        {"valid_from": "2026-12-31", "valid_to": "2026-01-01"},
        {"coverage_limit": "-1.00"},
        {"number": ""},
        {"program_name": ""},
    ],
)
def test_create_policy_validation(
    client: TestClient,
    admin_headers,
    patient,
    overrides: dict[str, object],
) -> None:
    response = client.post(
        "/policies",
        json=_payload(patient.id, **overrides),
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_list_policies_is_paginated(client: TestClient, admin_headers, patient) -> None:
    for index in range(3):
        payload = _payload(patient.id, number=f"POL-100{index}", program_name=f"Программа {index}")
        assert client.post("/policies", json=payload, headers=admin_headers).status_code == 201

    first_page = client.get("/policies?page=1&size=2", headers=admin_headers)
    second_page = client.get("/policies?page=2&size=2", headers=admin_headers)

    assert first_page.status_code == 200
    assert first_page.json()["total"] == 3
    assert first_page.json()["pages"] == 2
    assert len(first_page.json()["items"]) == 2
    assert len(second_page.json()["items"]) == 1


def test_list_policies_rejects_invalid_page(client: TestClient, admin_headers) -> None:
    assert client.get("/policies?page=0", headers=admin_headers).status_code == 422
    assert client.get("/policies?size=0", headers=admin_headers).status_code == 422
    assert client.get("/policies?size=101", headers=admin_headers).status_code == 422


def test_list_policies_search_by_number_and_patient(
    client: TestClient,
    admin_headers,
    patient,
    make_user,
) -> None:
    client.post("/policies", json=_payload(patient.id), headers=admin_headers)
    make_user("other@policies.example.com", full_name="Кузнецов Пётр")
    client.post(
        "/policies",
        json=_payload(patient.id, number="POL-OTHER", program_name="ДМС Премиум"),
        headers=admin_headers,
    )

    by_number = client.get("/policies?search=pol-other", headers=admin_headers)
    by_program = client.get("/policies?search=премиум", headers=admin_headers)
    by_patient = client.get("/policies?search=смирнова", headers=admin_headers)

    assert by_number.json()["total"] == 1
    assert by_program.json()["total"] == 1
    assert by_patient.json()["total"] == 2


def test_list_policies_filters_by_status_and_patient(
    client: TestClient,
    admin_headers,
    patient,
    make_user,
) -> None:
    make_user("second@policies.example.com", full_name="Второй Пациент")
    second = make_user("third@policies.example.com", full_name="Третий Пациент")
    client.post("/policies", json=_payload(patient.id), headers=admin_headers)
    client.post(
        "/policies",
        json=_payload(second.id, number="POL-2", status="BLOCKED"),
        headers=admin_headers,
    )

    blocked = client.get("/policies?status=BLOCKED", headers=admin_headers)
    by_patient = client.get(f"/policies?patient_id={patient.id}", headers=admin_headers)

    assert blocked.json()["total"] == 1
    assert blocked.json()["items"][0]["number"] == "POL-2"
    assert by_patient.json()["total"] == 1


def test_get_policy_detail_and_404(client: TestClient, admin_headers, patient) -> None:
    created = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()

    found = client.get(f"/policies/{created['id']}", headers=admin_headers)
    missing = client.get("/policies/424242", headers=admin_headers)

    assert found.status_code == 200
    assert found.json()["id"] == created["id"]
    assert missing.status_code == 404


def test_patch_policy_updates_only_given_fields(
    client: TestClient,
    admin_headers,
    patient,
    db_session: Session,
) -> None:
    created = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()

    response = client.patch(
        f"/policies/{created['id']}",
        json={"coverage_limit": "750000.00", "program_name": "ДМС Премиум"},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["coverage_limit"] == "750000.00"
    assert body["program_name"] == "ДМС Премиум"
    assert body["valid_to"] == "2026-12-31"
    assert body["remaining_limit"] == "750000.00"

    stored = db_session.get(Policy, created["id"])
    assert stored is not None
    assert stored.used_amount == Decimal("0.00")


def test_patch_policy_with_inverted_period(client: TestClient, admin_headers, patient) -> None:
    created = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()

    response = client.patch(
        f"/policies/{created['id']}",
        json={"valid_to": "2025-01-01"},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_policy_period"


def test_patch_policy_duplicate_number(
    client: TestClient,
    admin_headers,
    patient,
) -> None:
    first = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()
    client.post(
        "/policies",
        json=_payload(patient.id, number="POL-000002"),
        headers=admin_headers,
    )

    response = client.patch(
        f"/policies/{first['id']}",
        json={"number": "POL-000002"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "policy_number_exists"


def test_patch_policy_patient_role_validation(
    client: TestClient,
    admin_headers,
    patient,
    make_user,
) -> None:
    created = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()
    operator = make_user("operator@policies.example.com", role=RoleCode.OPERATOR)

    response = client.patch(
        f"/policies/{created['id']}",
        json={"patient_id": operator.id},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_patient"


def test_soft_delete_hides_policy_but_keeps_row(
    client: TestClient,
    admin_headers,
    patient,
    db_session: Session,
) -> None:
    created = client.post("/policies", json=_payload(patient.id), headers=admin_headers).json()

    deleted = client.delete(f"/policies/{created['id']}", headers=admin_headers)

    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/policies/{created['id']}", headers=admin_headers).status_code == 404

    listed = client.get("/policies", headers=admin_headers).json()
    assert listed["total"] == 0

    with_deleted = client.get("/policies?include_deleted=true", headers=admin_headers).json()
    assert with_deleted["total"] == 1

    stored = db_session.get(Policy, created["id"])
    assert stored is not None
    assert stored.deleted_at is not None
    assert stored.status is PolicyStatus.BLOCKED

    # Repeated deletion must not resurrect or crash; it is simply not found any more.
    assert client.delete(f"/policies/{created['id']}", headers=admin_headers).status_code == 404
