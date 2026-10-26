"""Tests for registration, JWT login and the current-user endpoint (US 1.1, 1.2)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import RoleCode
from app.models.user import User

REGISTER_PAYLOAD = {
    "email": "patient@example.com",
    "password": "Passw0rd!",
    "full_name": "Петров Пётр Петрович",
    "role": "patient",
}


def test_register_creates_user_and_hides_password(client: TestClient, db_session: Session) -> None:
    response = client.post("/auth/register", json=REGISTER_PAYLOAD)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "patient@example.com"
    assert body["role"] == "patient"
    assert "password" not in body
    assert "hashed_password" not in body

    stored = db_session.query(User).filter_by(email="patient@example.com").one()
    assert stored.hashed_password != REGISTER_PAYLOAD["password"]
    assert verify_password(REGISTER_PAYLOAD["password"], stored.hashed_password)


def test_register_defaults_to_patient_role(client: TestClient) -> None:
    payload = {key: value for key, value in REGISTER_PAYLOAD.items() if key != "role"}

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201
    assert response.json()["role"] == "patient"


@pytest.mark.parametrize("role", ["operator", "doctor", "financier", "admin"])
def test_register_rejects_non_patient_role_by_default(client: TestClient, role: str) -> None:
    """Staff accounts are provisioned by the administrator, not by self-registration."""
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": f"{role}@example.com", "role": role},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "role_selection_forbidden"


def test_register_allows_role_selection_when_enabled(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The switch exists for демо-режим, where the form exposes the role field."""
    monkeypatch.setattr(settings, "allow_public_role_selection", True)

    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": "doctor@example.com", "role": "doctor"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "doctor"


def test_register_duplicate_email_returns_conflict(client: TestClient) -> None:
    assert client.post("/auth/register", json=REGISTER_PAYLOAD).status_code == 201

    # Emails are unique case-insensitively; this is what stops duplicate accounts.
    duplicate = {**REGISTER_PAYLOAD, "email": "PATIENT@Example.com"}
    response = client.post("/auth/register", json=duplicate)

    assert response.status_code == 409
    assert response.json()["code"] == "email_already_exists"


@pytest.mark.parametrize(
    "payload",
    [
        {**REGISTER_PAYLOAD, "email": "not-an-email"},
        {**REGISTER_PAYLOAD, "email": "short@example.com", "password": "Pa1"},
        {**REGISTER_PAYLOAD, "email": "nodigit@example.com", "password": "PasswordOnly"},
        {**REGISTER_PAYLOAD, "email": "noletters@example.com", "password": "12345678"},
        {**REGISTER_PAYLOAD, "email": "long@example.com", "password": "A1" + "x" * 80},
        {**REGISTER_PAYLOAD, "email": "noname@example.com", "full_name": " "},
    ],
)
def test_register_validation_errors(client: TestClient, payload: dict[str, str]) -> None:
    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422, response.text


def test_register_trims_full_name(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "full_name": "  Петров   Пётр  "},
    )

    assert response.status_code == 201
    assert response.json()["full_name"] == "Петров Пётр"


def test_login_returns_token_and_profile(client: TestClient, make_user) -> None:
    make_user("login@example.com", role=RoleCode.OPERATOR)

    response = client.post(
        "/auth/login",
        data={"username": "login@example.com", "password": "Passw0rd!"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == settings.access_token_expire_minutes * 60
    assert body["user"]["role"] == "operator"
    assert body["access_token"]

    decoded = jwt.decode(
        body["access_token"],
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert decoded["role"] == "operator"
    assert decoded["exp"] - decoded["iat"] == settings.access_token_expire_minutes * 60


def test_login_is_case_insensitive_for_email(client: TestClient, make_user) -> None:
    make_user("Mixed.Case@Example.com")

    response = client.post(
        "/auth/login",
        data={"username": "mixed.case@example.com", "password": "Passw0rd!"},
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("unknown@example.com", "Passw0rd!"),
        ("wrongpass@example.com", "WrongPass1"),
    ],
)
def test_login_invalid_credentials(
    client: TestClient,
    make_user,
    email: str,
    password: str,
) -> None:
    make_user("wrongpass@example.com")

    response = client.post("/auth/login", data={"username": email, "password": password})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_disabled_account(client: TestClient, make_user) -> None:
    make_user("disabled@example.com", is_active=False)

    response = client.post(
        "/auth/login",
        data={"username": "disabled@example.com", "password": "Passw0rd!"},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_me_returns_current_user(client: TestClient, make_user, auth_headers) -> None:
    user = make_user("me@example.com", full_name="Сидоров Сидор")
    headers = auth_headers("me@example.com")

    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["id"] == user.id
    assert response.json()["full_name"] == "Сидоров Сидор"


def test_me_without_token(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


def test_me_with_garbage_token(client: TestClient) -> None:
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


def test_me_with_expired_token(client: TestClient, make_user) -> None:
    user = make_user("expired@example.com")
    token = create_access_token(subject=user.id, role=user.role.value, expires_minutes=-1)

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


def test_me_with_token_of_deleted_user(client: TestClient, db_session: Session, make_user) -> None:
    user = make_user("deleted@example.com")
    token = create_access_token(subject=user.id + 999, role=user.role.value)

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    db_session.query(User).delete()


def test_hash_password_is_salted() -> None:
    first = hash_password("Passw0rd!")
    second = hash_password("Passw0rd!")

    assert first != second
    assert verify_password("Passw0rd!", first)
    assert not verify_password("Passw0rd?", first)


def test_verify_password_with_corrupted_hash() -> None:
    assert verify_password("Passw0rd!", "not-a-bcrypt-hash") is False


def test_access_token_contains_utc_timestamps() -> None:
    token = create_access_token(subject=1, role="patient")
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])

    now = int(datetime.now(timezone.utc).timestamp())
    assert abs(payload["iat"] - now) < 60
    assert payload["exp"] - payload["iat"] == timedelta(
        minutes=settings.access_token_expire_minutes
    ).seconds
