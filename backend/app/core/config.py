"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the MedInsurance backend.

    Attributes:
        app_name: Human readable application name shown in Swagger.
        app_version: Semantic version of the running increment.
        environment: Deployment environment marker (``local``, ``docker``, ``test``).
        database_url: SQLAlchemy connection URL.
        jwt_secret_key: Secret used to sign JWT access tokens.
        jwt_algorithm: JWT signing algorithm.
        access_token_expire_minutes: Access token lifetime in minutes (1 hour by default).
        cors_origins: Allowed CORS origins for the SPA client.
        allow_public_role_selection: Whether ``POST /auth/register`` accepts a non-patient
            ``role``. Disabled by default: only ``patient`` can self-register, while
            operator/doctor/financier/admin accounts are provisioned by the administrator or
            by ``scripts/seed_demo.py``. The field stays in the contract so the switch can be
            enabled for a demo without a breaking change.
        sql_echo: Echo SQL statements to stdout (debugging only).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "MedInsurance API"
    app_version: str = "1.0.0"
    environment: str = "local"

    database_url: str = Field(
        default="postgresql+psycopg://dms:dms@localhost:5432/dms",
        validation_alias="DATABASE_URL",
    )

    jwt_secret_key: str = Field(
        default="change-me-in-production-please-use-env-variable",
        validation_alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=1)

    # ``NoDecode`` disables pydantic-settings' JSON decoding for complex types, so the
    # comma separated form used in docker-compose / .env reaches the validator below
    # instead of failing with "Expecting value".
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8080",
        ]
    )

    allow_public_role_selection: bool = False
    sql_echo: bool = False
    upload_dir: str = Field(default="uploads", validation_alias="UPLOAD_DIR")
    max_upload_size_mb: int = Field(default=10, ge=1, le=50)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Allow ``CORS_ORIGINS`` to be provided as a comma separated string."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_test(self) -> bool:
        """Return ``True`` when the application runs against a test database."""
        return self.environment == "test"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()


settings: Settings = get_settings()
