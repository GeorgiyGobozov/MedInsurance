"""Smoke tests for the service endpoints and the generated OpenAPI document (US 1.8)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

EXPECTED_PATHS = {
    "/health",
    "/auth/register",
    "/auth/login",
    "/auth/me",
    "/policies",
    "/policies/{policy_id}",
    "/claims",
    "/claims/{claim_id}",
    "/claims/{claim_id}/submit",
    "/claims/{claim_id}/policy-check",
    "/claims/{claim_id}/medical-decision",
    "/claims/{claim_id}/finance-decision",
    "/claims/{claim_id}/files",
    "/notifications",
    "/registries",
    "/reports/summary",
}


def test_health(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": "1.0.0",
        "environment": "local",
    }


def test_root_index(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"


def test_openapi_contains_all_sprint_one_routes(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    assert EXPECTED_PATHS.issubset(document["paths"].keys())


def test_openapi_declares_bearer_authentication(client: TestClient) -> None:
    document = client.get("/openapi.json").json()

    schemes = document["components"]["securitySchemes"]
    assert "OAuth2PasswordBearer" in schemes
    assert schemes["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"] == "/auth/login"


def test_openapi_has_russian_tags(client: TestClient) -> None:
    document = client.get("/openapi.json").json()

    tag_names = {tag["name"] for tag in document["tags"]}
    assert {"Сервис", "Аутентификация", "Полисы", "Заявки"}.issubset(tag_names)


def test_openapi_documents_error_responses(client: TestClient) -> None:
    document = client.get("/openapi.json").json()
    create_policy = document["paths"]["/policies"]["post"]

    assert "409" in create_policy["responses"]


@pytest.mark.parametrize("path", ["/docs", "/redoc"])
def test_swagger_ui_is_available(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
