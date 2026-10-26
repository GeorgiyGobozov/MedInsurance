"""Tests for environment-driven settings parsing.

The Docker deployment passes ``CORS_ORIGINS`` as a comma separated string. pydantic-settings
tries to JSON-decode complex (list) fields before validators run, which used to abort start-up
with "Expecting value" inside the container; these tests pin the supported forms.
"""

from __future__ import annotations

import pytest

from app.core.config import Settings


def test_cors_origins_accepts_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.example,http://b.example")

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["http://a.example", "http://b.example"]


def test_cors_origins_trims_spaces_and_skips_empty_items(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", " http://a.example , ,http://b.example ")

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["http://a.example", "http://b.example"]


def test_cors_origins_defaults_when_env_is_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    settings = Settings(_env_file=None)

    assert "http://localhost:8080" in settings.cors_origins
    assert all(origin.startswith("http://") for origin in settings.cors_origins)


def test_database_url_is_read_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@db:5432/dms")

    settings = Settings(_env_file=None)

    assert settings.database_url == "postgresql+psycopg://user:pass@db:5432/dms"
