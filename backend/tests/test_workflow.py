"""End-to-end workflow tests for the claim, finance and registry flows."""

from __future__ import annotations

from collections.abc import Generator
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.models.enums import RoleCode


@pytest.fixture()
def upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Path, None, None]:
    """Point the document storage at an isolated directory for the test."""
    target = Path(__file__).resolve().parent / "_tmp" / "uploads"
    target.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "upload_dir", str(target))
    yield target


def _create_claim(
    client: TestClient,
    headers: dict[str, str],
    *,
    policy_id: int | None = None,
    organization_id: int | None = None,
    amount: str = "10000.00",
) -> dict:
    response = client.post(
        "/claims",
        headers=headers,
        json={
            "policy_id": policy_id,
            "medical_organization_id": organization_id,
            "service_description": "Консультация кардиолога и ЭКГ",
            "diagnosis": "I10",
            "requested_amount": amount,
            "comment": "Плановое наблюдение",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _setup_people(make_user, make_policy):
    patient = make_user("patient@example.com", RoleCode.PATIENT, full_name="Петров Пётр")
    operator = make_user("operator@example.com", RoleCode.OPERATOR, full_name="Оператор Ольга")
    doctor = make_user("doctor@example.com", RoleCode.DOCTOR, full_name="Врач Виктор")
    financier = make_user("financier@example.com", RoleCode.FINANCIER, full_name="Финансист Фёдор")
    admin = make_user("admin@example.com", RoleCode.ADMIN, full_name="Админ Анна")
    policy = make_policy(patient, number="POL-9001", coverage_limit=Decimal("500000.00"))
    return patient, operator, doctor, financier, admin, policy


def test_full_claim_workflow_and_registry(
    client: TestClient,
    make_user,
    make_policy,
    auth_headers,
    upload_dir: Path,
) -> None:
    """The claim moves from draft to paid through every role and lands in a registry."""
    patient, operator, doctor, financier, admin, policy = _setup_people(make_user, make_policy)

    organization = client.post(
        "/organizations",
        headers=auth_headers("admin@example.com"),
        json={"name": "Клиника Здоровье", "inn": "7701234567", "is_active": True},
    )
    assert organization.status_code == 201, organization.text
    organization_id = organization.json()["id"]

    claim = _create_claim(
        client,
        auth_headers("patient@example.com"),
        policy_id=policy.id,
        organization_id=organization_id,
    )
    assert claim["status"] == "DRAFT"

    # Documents can be attached to a draft.
    upload = client.post(
        f"/claims/{claim['id']}/files",
        headers=auth_headers("patient@example.com"),
        files={"file": ("referral.pdf", b"%PDF-1.4 test", "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    file_id = upload.json()["id"]

    detail = client.get(f"/claims/{claim['id']}", headers=auth_headers("patient@example.com"))
    assert [item["id"] for item in detail.json()["files"]] == [file_id]

    download = client.get(
        f"/claims/{claim['id']}/files/{file_id}/download",
        headers=auth_headers("patient@example.com"),
    )
    assert download.status_code == 200
    assert download.content == b"%PDF-1.4 test"

    submitted = client.post(
        f"/claims/{claim['id']}/submit",
        headers=auth_headers("patient@example.com"),
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "SUBMITTED"

    # The operator sees the claim in the queue and gets a notification.
    queue = client.get(
        "/claims/queue",
        headers=auth_headers("operator@example.com"),
        params={"scope": "operator"},
    )
    assert [item["id"] for item in queue.json()["items"]] == [claim["id"]]
    assert client.get(
        "/notifications/summary", headers=auth_headers("operator@example.com")
    ).json()["unread"] >= 1

    checked = client.post(
        f"/claims/{claim['id']}/policy-check",
        headers=auth_headers("operator@example.com"),
        json={"approved": True, "comment": "Полис действует"},
    )
    assert checked.status_code == 200, checked.text
    assert checked.json()["status"] == "POLICY_CHECK_OK"

    reviewed = client.post(
        f"/claims/{claim['id']}/medical-review",
        headers=auth_headers("doctor@example.com"),
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "MEDICAL_REVIEW"

    decided = client.post(
        f"/claims/{claim['id']}/medical-decision",
        headers=auth_headers("doctor@example.com"),
        json={"decision": "APPROVED", "comment": "Показано", "approved_amount": "8000.00"},
    )
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "APPROVED"
    assert decided.json()["approved_amount"] == "8000.00"

    started = client.post(
        f"/claims/{claim['id']}/finance-start",
        headers=auth_headers("financier@example.com"),
        json={"comment": "В работу"},
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "FINANCE_REVIEW"

    financed = client.post(
        f"/claims/{claim['id']}/finance-decision",
        headers=auth_headers("financier@example.com"),
        json={
            "decision": "APPROVED",
            "payment_type": "ACTUAL",
            "approved_amount": "8000.00",
            "comment": "Согласовано",
        },
    )
    assert financed.status_code == 200, financed.text
    assert financed.json()["status"] == "FINANCE_APPROVED"
    assert financed.json()["payment_type"] == "ACTUAL"

    registry = client.post(
        "/registries",
        headers=auth_headers("financier@example.com"),
        json={
            "medical_organization_id": organization_id,
            "payment_type": "ACTUAL",
            "period_start": date.today().isoformat(),
            "period_end": date.today().isoformat(),
        },
    )
    assert registry.status_code == 201, registry.text
    registry_body = registry.json()
    assert registry_body["total_amount"] == "8000.00"
    assert len(registry_body["payments"]) == 1
    assert registry_body["payments"][0]["claim_id"] == claim["id"]

    sent = client.post(
        f"/registries/{registry_body['id']}/status",
        headers=auth_headers("financier@example.com"),
        params={"target": "SENT"},
    )
    assert sent.status_code == 200, sent.text
    assert sent.json()["status"] == "SENT"

    paid = client.post(
        f"/registries/{registry_body['id']}/status",
        headers=auth_headers("financier@example.com"),
        params={"target": "PAID"},
    )
    assert paid.status_code == 200, paid.text
    assert paid.json()["status"] == "PAID"

    paid_claim = client.get(
        f"/claims/{claim['id']}", headers=auth_headers("patient@example.com")
    ).json()
    assert paid_claim["status"] == "PAID"
    assert paid_claim["payment_type"] == "ACTUAL"

    export = client.get(
        f"/registries/{registry_body['id']}/export",
        headers=auth_headers("financier@example.com"),
    )
    assert export.status_code == 200
    assert export.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert export.content[:2] == b"PK"

    summary = client.get("/reports/summary", headers=auth_headers("admin@example.com"))
    assert summary.status_code == 200, summary.text
    assert summary.json()["paid_claims"] == 1
    assert summary.json()["paid_amount"] == "8000.00"


def test_submit_requires_policy(client: TestClient, make_user, auth_headers) -> None:
    make_user("patient@example.com", RoleCode.PATIENT)
    claim = _create_claim(client, auth_headers("patient@example.com"))

    response = client.post(
        f"/claims/{claim['id']}/submit", headers=auth_headers("patient@example.com")
    )
    assert response.status_code == 409
    assert response.json()["code"] == "policy_not_available"


def test_policy_rejection_requires_comment(
    client: TestClient, make_user, make_policy, auth_headers
) -> None:
    patient = make_user("patient@example.com", RoleCode.PATIENT)
    make_user("operator@example.com", RoleCode.OPERATOR)
    policy = make_policy(patient)
    claim = _create_claim(client, auth_headers("patient@example.com"), policy_id=policy.id)
    client.post(f"/claims/{claim['id']}/submit", headers=auth_headers("patient@example.com"))

    response = client.post(
        f"/claims/{claim['id']}/policy-check",
        headers=auth_headers("operator@example.com"),
        json={"approved": False, "comment": ""},
    )
    assert response.status_code == 422


def test_invalid_transition_returns_conflict(
    client: TestClient, make_user, make_policy, auth_headers
) -> None:
    patient = make_user("patient@example.com", RoleCode.PATIENT)
    make_user("operator@example.com", RoleCode.OPERATOR)
    policy = make_policy(patient)
    claim = _create_claim(client, auth_headers("patient@example.com"), policy_id=policy.id)

    response = client.post(
        f"/claims/{claim['id']}/policy-check",
        headers=auth_headers("operator@example.com"),
        json={"approved": True, "comment": "ok"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "invalid_transition"


def test_patient_cannot_read_foreign_claim(
    client: TestClient, make_user, make_policy, auth_headers
) -> None:
    owner = make_user("owner@example.com", RoleCode.PATIENT)
    make_user("other@example.com", RoleCode.PATIENT)
    policy = make_policy(owner)
    claim = _create_claim(client, auth_headers("owner@example.com"), policy_id=policy.id)

    response = client.get(f"/claims/{claim['id']}", headers=auth_headers("other@example.com"))
    assert response.status_code == 403


def test_operator_cannot_make_medical_decision(
    client: TestClient, make_user, make_policy, auth_headers
) -> None:
    patient = make_user("patient@example.com", RoleCode.PATIENT)
    make_user("operator@example.com", RoleCode.OPERATOR)
    policy = make_policy(patient)
    claim = _create_claim(client, auth_headers("patient@example.com"), policy_id=policy.id)
    client.post(f"/claims/{claim['id']}/submit", headers=auth_headers("patient@example.com"))

    response = client.post(
        f"/claims/{claim['id']}/medical-decision",
        headers=auth_headers("operator@example.com"),
        json={"decision": "APPROVED", "comment": "ok"},
    )
    assert response.status_code == 403


def test_registry_requires_eligible_claims(
    client: TestClient, make_user, auth_headers
) -> None:
    make_user("admin@example.com", RoleCode.ADMIN)
    organization = client.post(
        "/organizations",
        headers=auth_headers("admin@example.com"),
        json={"name": "Пустая клиника", "inn": "7709876543", "is_active": True},
    )
    assert organization.status_code == 201

    response = client.post(
        "/registries",
        headers=auth_headers("admin@example.com"),
        json={
            "medical_organization_id": organization.json()["id"],
            "payment_type": "ADVANCE",
            "period_start": "2026-01-01",
            "period_end": "2026-12-31",
        },
    )
    assert response.status_code == 409


def test_admin_can_create_and_disable_user(
    client: TestClient, make_user, auth_headers
) -> None:
    make_user("admin@example.com", RoleCode.ADMIN)
    headers = auth_headers("admin@example.com")

    created = client.post(
        "/auth/users",
        headers=headers,
        json={
            "email": "newdoctor@example.com",
            "full_name": "Новый Врач",
            "password": "Passw0rd!",
            "role": "doctor",
        },
    )
    assert created.status_code == 201, created.text

    disabled = client.patch(
        f"/auth/users/{created.json()['id']}/active",
        headers=headers,
        json={"is_active": False},
    )
    assert disabled.status_code == 200
    assert disabled.json()["is_active"] is False
