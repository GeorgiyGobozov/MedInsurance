"""Shared pytest fixtures: isolated SQLite database, TestClient and domain factories."""

from __future__ import annotations

from collections.abc import Generator, Iterator
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.enums import PolicyStatus, RoleCode
from app.models.policy import Policy
from app.models.user import User

DEFAULT_PASSWORD = "Passw0rd!"

# ``pytest``'s ``tmp_path`` creates directories with owner-only permissions, which the
# sandboxed test runner cannot write to. This directory is created by us with inherited
# permissions instead.
TEST_DB_DIR = Path(__file__).resolve().parent / "_tmp"


@pytest.fixture()
def db_engine() -> Iterator[Engine]:
    """Create a throw-away SQLite database with the full schema for a single test.

    Yields:
        Engine bound to a temporary SQLite file.
    """
    TEST_DB_DIR.mkdir(parents=True, exist_ok=True)
    db_path = TEST_DB_DIR / f"test-{uuid4().hex}.db"
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    # SQLite's built-in LOWER() only folds ASCII, while PostgreSQL folds Cyrillic too. The
    # application relies on ``func.lower()`` for case-insensitive search, so register a
    # Unicode-aware override to keep the test database faithful to production.
    @event.listens_for(engine, "connect")
    def _register_unicode_lower(dbapi_connection, _record) -> None:
        dbapi_connection.create_function(
            "lower",
            1,
            lambda value: value.lower() if isinstance(value, str) else value,
            deterministic=True,
        )

    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()
        db_path.unlink(missing_ok=True)



@pytest.fixture()
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    """Provide a session bound to the test database.

    Yields:
        SQLAlchemy session.
    """
    factory = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a TestClient that talks to the test database.

    Yields:
        Configured FastAPI test client.
    """

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db_session: Session):
    """Return a factory that inserts a user with a hashed password."""

    def _make_user(
        email: str,
        role: RoleCode = RoleCode.PATIENT,
        password: str = DEFAULT_PASSWORD,
        full_name: str = "Иванов Иван Иванович",
        is_active: bool = True,
    ) -> User:
        user = User(
            email=email.lower(),
            full_name=full_name,
            hashed_password=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _make_user


@pytest.fixture()
def make_policy(db_session: Session):
    """Return a factory that inserts a policy for a patient."""

    def _make_policy(
        patient: User,
        number: str = "POL-0001",
        program_name: str = "ДМС Стандарт",
        coverage_limit: Decimal = Decimal("500000.00"),
        used_amount: Decimal = Decimal("0.00"),
        status: PolicyStatus = PolicyStatus.ACTIVE,
        valid_from: date | None = None,
        valid_to: date | None = None,
    ) -> Policy:
        today = date.today()
        policy = Policy(
            number=number,
            patient_id=patient.id,
            program_name=program_name,
            insurance_company="MedInsurance",
            valid_from=valid_from or today - timedelta(days=30),
            valid_to=valid_to or today + timedelta(days=335),
            coverage_limit=coverage_limit,
            used_amount=used_amount,
            status=status,
        )
        db_session.add(policy)
        db_session.commit()
        db_session.refresh(policy)
        return policy

    return _make_policy


@pytest.fixture()
def auth_headers(client: TestClient):
    """Return a helper that logs a user in and builds an Authorization header."""

    def _auth_headers(email: str, password: str = DEFAULT_PASSWORD) -> dict[str, str]:
        response = client.post(
            "/auth/login",
            data={"username": email, "password": password},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _auth_headers
