"""Tests for the patient policy list and the admin user directory."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.models.enums import RoleCode


def test_patient_sees_only_own_policies(
    client: TestClient,
    make_user,
    make_policy,
    auth_headers,
) -> None:
    patient = make_user("mine-owner@example.com", full_name="Мой Полис")
    other = make_user("mine-other@example.com", full_name="Чужой Полис")
    make_policy(patient, number="POL-MINE-1")
    make_policy(other, number="POL-OTHER-1")

    response = client.get("/policies/mine", headers=auth_headers(patient.email))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 1
    assert [item["number"] for item in body["items"]] == ["POL-MINE-1"]


def test_patient_sees_no_foreign_policies(client: TestClient, make_user, make_policy, auth_headers) -> None:
    patient = make_user("empty-owner@example.com")
    other = make_user("has-policy@example.com")
    make_policy(other, number="POL-NOT-MINE")

    response = client.get("/policies/mine", headers=auth_headers(patient.email))

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_policies_mine_returns_404_code_for_staff(client: TestClient, make_user, auth_headers) -> None:
    doctor = make_user("mine-doctor@example.com", role=RoleCode.DOCTOR)

    response = client.get("/policies/mine", headers=auth_headers(doctor.email))

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_admin_user_directory(client: TestClient, make_user, auth_headers) -> None:
    admin = make_user("directory-admin@example.com", role=RoleCode.ADMIN)
    make_user("directory-patient@example.com", full_name="Пациентов Павел")
    make_user("directory-doctor@example.com", role=RoleCode.DOCTOR, full_name="Докторов Дмитрий")

    response = client.get("/auth/users", headers=auth_headers(admin.email))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] >= 3
    assert all("hashed_password" not in item for item in body["items"])


def test_admin_user_directory_filters_by_role(client: TestClient, make_user, auth_headers) -> None:
    admin = make_user("filter-admin@example.com", role=RoleCode.ADMIN)
    make_user("filter-patient@example.com")

    response = client.get("/auth/users?role=patient", headers=auth_headers(admin.email))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["role"] == "patient"


def test_admin_user_directory_search(client: TestClient, make_user, auth_headers) -> None:
    admin = make_user(
        "search-admin@example.com",
        role=RoleCode.ADMIN,
        full_name="Администратор Системы",
    )
    make_user("ivanov@example.com", full_name="Иванов Иван Иванович")

    response = client.get("/auth/users?search=иванов", headers=auth_headers(admin.email))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["email"] == "ivanov@example.com"


def test_user_directory_is_admin_only(client: TestClient, make_user, auth_headers) -> None:
    operator = make_user("directory-operator@example.com", role=RoleCode.OPERATOR)

    response = client.get("/auth/users", headers=auth_headers(operator.email))

    assert response.status_code == 403
