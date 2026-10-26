"""Tests for claim draft creation, access rules and editing (US 1.6)."""

from __future__ import annotations

import re
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.enums import ClaimStatus, PaymentType, RoleCode
from app.models.user import MedicalOrganization

CLAIM_NUMBER_PATTERN = re.compile(r"^CLM-\d{4}-\d{6}$")


@pytest.fixture()
def patient(make_user):
    """Author of the claims under test."""
    return make_user("claimant@example.com", full_name="Орлов Дмитрий Сергеевич")


@pytest.fixture()
def other_patient(make_user):
    """Another insured person, used to prove isolation between patients."""
    return make_user("other-claimant@example.com", full_name="Белова Ольга Игоревна")


@pytest.fixture()
def patient_headers(patient, auth_headers) -> dict[str, str]:
    """Authorization headers of the claim author."""
    return auth_headers(patient.email)


@pytest.fixture()
def own_policy(patient, make_policy):
    """Policy issued to the claim author."""
    return make_policy(patient, number="POL-CLAIM-1")


def _payload(policy_id: int | None = None, **overrides: object) -> dict[str, object]:
    """Build a claim creation payload."""
    payload: dict[str, object] = {
        "service_description": "Консультация кардиолога",
        "diagnosis": "I10",
    }
    if policy_id is not None:
        payload["policy_id"] = policy_id
    payload.update(overrides)
    return payload


def test_create_draft(client: TestClient, patient, patient_headers, own_policy) -> None:
    response = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DRAFT"
    assert CLAIM_NUMBER_PATTERN.match(body["number"]), body["number"]
    assert body["author_id"] == patient.id
    assert body["policy_id"] == own_policy.id
    assert body["submitted_at"] is None
    assert body["payment_type"] is None
    assert len(body["history"]) == 1
    assert body["history"][0]["action"] == "CREATED"
    assert body["history"][0]["from_status"] is None
    assert body["history"][0]["to_status"] == "DRAFT"
    assert body["history"][0]["user_id"] == patient.id


def test_create_draft_without_policy(client: TestClient, patient_headers) -> None:
    response = client.post("/claims", json=_payload(), headers=patient_headers)

    assert response.status_code == 201
    assert response.json()["policy_id"] is None


def test_claim_numbers_are_sequential_and_unique(
    client: TestClient,
    patient_headers,
    own_policy,
) -> None:
    first = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()
    second = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    assert first["number"] != second["number"]
    assert int(second["number"][-6:]) == int(first["number"][-6:]) + 1


def test_create_draft_with_foreign_policy(
    client: TestClient,
    patient_headers,
    other_patient,
    make_policy,
) -> None:
    foreign = make_policy(other_patient, number="POL-FOREIGN-1")

    response = client.post("/claims", json=_payload(foreign.id), headers=patient_headers)

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_create_draft_with_unknown_policy(client: TestClient, patient_headers) -> None:
    response = client.post("/claims", json=_payload(999999), headers=patient_headers)

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_create_draft_with_deleted_policy(
    client: TestClient,
    patient_headers,
    own_policy,
    db_session: Session,
) -> None:
    from datetime import datetime, timezone

    own_policy.deleted_at = datetime.now(timezone.utc)
    db_session.commit()

    response = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)

    assert response.status_code == 404


def test_create_draft_with_medical_organization(
    client: TestClient,
    patient_headers,
    own_policy,
    db_session: Session,
) -> None:
    organization = MedicalOrganization(name="ГКБ №1", inn="4823000001")
    db_session.add(organization)
    db_session.commit()
    db_session.refresh(organization)

    response = client.post(
        "/claims",
        json=_payload(own_policy.id, medical_organization_id=organization.id),
        headers=patient_headers,
    )

    assert response.status_code == 201
    assert response.json()["medical_organization_id"] == organization.id


def test_create_draft_with_unknown_medical_organization(
    client: TestClient,
    patient_headers,
    own_policy,
) -> None:
    response = client.post(
        "/claims",
        json=_payload(own_policy.id, medical_organization_id=999999),
        headers=patient_headers,
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "overrides",
    [
        {"requested_amount": "-1.00"},
        {"requested_amount": "10.005"},
        {"diagnosis": "x" * 501},
        {"service_description": "x" * 4001},
    ],
)
def test_create_draft_validation(
    client: TestClient,
    patient_headers,
    own_policy,
    overrides: dict[str, object],
) -> None:
    response = client.post(
        "/claims",
        json=_payload(own_policy.id, **overrides),
        headers=patient_headers,
    )

    assert response.status_code == 422


def test_create_draft_strips_blank_text(client: TestClient, patient_headers, own_policy) -> None:
    response = client.post(
        "/claims",
        json=_payload(own_policy.id, diagnosis="   "),
        headers=patient_headers,
    )

    assert response.status_code == 201
    assert response.json()["diagnosis"] is None


def test_list_own_claims_only(
    client: TestClient,
    patient,
    other_patient,
    patient_headers,
    auth_headers,
    own_policy,
    make_policy,
) -> None:
    client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)
    client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)
    other_policy = make_policy(other_patient, number="POL-OTHER-2")
    client.post("/claims", json=_payload(other_policy.id), headers=auth_headers(other_patient.email))

    response = client.get("/claims", headers=patient_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert {item["author_id"] for item in body["items"]} == {patient.id}


def test_list_own_claims_is_paginated(client: TestClient, patient_headers, own_policy) -> None:
    for _ in range(3):
        client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)

    response = client.get("/claims?page=1&size=2", headers=patient_headers)

    assert response.json()["total"] == 3
    assert response.json()["pages"] == 2
    assert len(response.json()["items"]) == 2


def test_list_own_claims_filters_by_status(
    client: TestClient,
    patient_headers,
    own_policy,
    db_session: Session,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()
    client.post("/claims", json=_payload(own_policy.id), headers=patient_headers)

    claim = db_session.get(Claim, created["id"])
    assert claim is not None
    claim.status = ClaimStatus.APPROVED
    db_session.commit()

    drafts = client.get("/claims?status=DRAFT", headers=patient_headers).json()
    approved = client.get("/claims?status=APPROVED", headers=patient_headers).json()

    assert drafts["total"] == 1
    assert approved["total"] == 1
    assert approved["items"][0]["id"] == created["id"]


def test_get_claim_detail_for_author(
    client: TestClient,
    patient_headers,
    patient,
    own_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    response = client.get(f"/claims/{created['id']}", headers=patient_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["author"]["id"] == patient.id
    assert body["policy"]["number"] == "POL-CLAIM-1"
    assert len(body["history"]) == 1


def test_get_claim_detail_forbidden_for_other_patient(
    client: TestClient,
    patient_headers,
    other_patient,
    auth_headers,
    own_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    response = client.get(f"/claims/{created['id']}", headers=auth_headers(other_patient.email))

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


@pytest.mark.parametrize("role", [RoleCode.OPERATOR, RoleCode.DOCTOR, RoleCode.FINANCIER, RoleCode.ADMIN])
def test_staff_can_read_any_claim(
    client: TestClient,
    patient_headers,
    own_policy,
    make_user,
    auth_headers,
    role: RoleCode,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()
    staff = make_user(f"staff-{role.value}@example.com", role=role)

    response = client.get(f"/claims/{created['id']}", headers=auth_headers(staff.email))

    assert response.status_code == 200


def test_get_unknown_claim(client: TestClient, patient_headers) -> None:
    response = client.get("/claims/999999", headers=patient_headers)

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_update_draft_appends_history(
    client: TestClient,
    patient_headers,
    patient,
    own_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    response = client.patch(
        f"/claims/{created['id']}",
        json={"service_description": "МРТ головного мозга", "requested_amount": "15000.00"},
        headers=patient_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["service_description"] == "МРТ головного мозга"
    assert Decimal(body["requested_amount"]) == Decimal("15000.00")
    assert body["diagnosis"] == "I10"
    assert [entry["action"] for entry in body["history"]] == ["CREATED", "UPDATED"]
    assert body["history"][1]["user_id"] == patient.id


def test_update_draft_ignores_empty_payload(
    client: TestClient,
    patient_headers,
    own_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    response = client.patch(f"/claims/{created['id']}", json={}, headers=patient_headers)

    assert response.status_code == 200
    assert len(response.json()["history"]) == 1


def test_update_foreign_draft_is_forbidden(
    client: TestClient,
    patient_headers,
    other_patient,
    auth_headers,
    own_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    response = client.patch(
        f"/claims/{created['id']}",
        json={"diagnosis": "J45"},
        headers=auth_headers(other_patient.email),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_update_submitted_claim_is_locked(
    client: TestClient,
    patient_headers,
    own_policy,
    db_session: Session,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()
    claim = db_session.get(Claim, created["id"])
    assert claim is not None
    claim.status = ClaimStatus.SUBMITTED
    db_session.commit()

    response = client.patch(
        f"/claims/{created['id']}",
        json={"diagnosis": "J45"},
        headers=patient_headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "claim_locked"


def test_update_draft_to_foreign_policy(
    client: TestClient,
    patient_headers,
    own_policy,
    other_patient,
    make_policy,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()
    foreign = make_policy(other_patient, number="POL-FOREIGN-2")

    response = client.patch(
        f"/claims/{created['id']}",
        json={"policy_id": foreign.id},
        headers=patient_headers,
    )

    assert response.status_code == 403


def test_draft_payment_fields_are_reserved_for_finance_sprint(
    client: TestClient,
    patient_headers,
    own_policy,
    db_session: Session,
) -> None:
    created = client.post("/claims", json=_payload(own_policy.id), headers=patient_headers).json()

    # ``payment_type`` is not editable through the Sprint 1 API, but the column exists so the
    # financial sprint does not need a destructive migration.
    claim = db_session.get(Claim, created["id"])
    assert claim is not None
    claim.payment_type = PaymentType.ACTUAL
    db_session.commit()
    db_session.refresh(claim)
    assert claim.payment_type is PaymentType.ACTUAL
