"""Database-level constraint tests.

The application validates values through Pydantic and SQLAlchemy enums; these tests prove
that the schema itself also refuses invalid data, which is what protects the database when
rows are written by migrations, scripts or future services.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError


def test_users_role_check_constraint(db_engine: Engine) -> None:
    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users "
                    "(email, full_name, hashed_password, role, is_active, created_at, updated_at) "
                    "VALUES ('bad@example.com', 'Bad Role', 'hash', 'superuser', 1, "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )


def test_policy_period_check_constraint(db_engine: Engine) -> None:
    with db_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, email, full_name, hashed_password, role, is_active, created_at, updated_at) "
                "VALUES (1, 'owner@example.com', 'Owner', 'hash', 'patient', 1, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )

    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO policies "
                    "(number, patient_id, program_name, insurance_company, valid_from, valid_to, "
                    "coverage_limit, used_amount, status, created_at, updated_at) "
                    "VALUES ('POL-BAD', 1, 'ДМС', 'MedInsurance', '2026-12-31', '2026-01-01', "
                    "100000, 0, 'ACTIVE', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )


def test_claim_status_check_constraint(db_engine: Engine) -> None:
    with db_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, email, full_name, hashed_password, role, is_active, created_at, updated_at) "
                "VALUES (1, 'author@example.com', 'Author', 'hash', 'patient', 1, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO claims "
                "(number, author_id, status, created_at, updated_at) "
                "VALUES ('CLM-BAD', 1, 'DRAFT', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )

    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            connection.execute(
                text("UPDATE claims SET status = 'LOST' WHERE number = 'CLM-BAD'")
            )


def test_policy_number_is_unique(db_engine: Engine) -> None:
    with db_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, email, full_name, hashed_password, role, is_active, created_at, updated_at) "
                "VALUES (1, 'dup@example.com', 'Dup', 'hash', 'patient', 1, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO policies "
                "(number, patient_id, program_name, insurance_company, valid_from, valid_to, "
                "coverage_limit, used_amount, status, created_at, updated_at) "
                "VALUES ('POL-DUP', 1, 'ДМС', 'MedInsurance', '2026-01-01', '2026-12-31', "
                "100000, 0, 'ACTIVE', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )

    with pytest.raises(IntegrityError):
        with db_engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO policies "
                    "(number, patient_id, program_name, insurance_company, valid_from, valid_to, "
                    "coverage_limit, used_amount, status, created_at, updated_at) "
                    "VALUES ('POL-DUP', 1, 'ДМС', 'MedInsurance', '2026-01-01', '2026-12-31', "
                    "100000, 0, 'ACTIVE', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )
