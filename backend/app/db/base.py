"""Declarative base and shared model helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Explicit naming convention keeps Alembic autogenerate output deterministic and lets
# ``alembic downgrade`` drop constraints by name on PostgreSQL.
NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def utcnow() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Adds ``created_at`` / ``updated_at`` columns maintained by the database."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


def enum_values(enum_cls: type[Enum]) -> list[str]:
    """Return the stored values of a string enum.

    Args:
        enum_cls: Enumeration class.

    Returns:
        List of member values, used so the database stores ``patient`` instead of ``PATIENT``.
    """
    return [str(member.value) for member in enum_cls]


def enum_type(enum_cls: type[Enum], length: int = 32) -> Any:
    """Build a portable, non-native SQLAlchemy enum type.

    ``native_enum=False`` renders ``VARCHAR`` instead of a PostgreSQL ``CREATE TYPE``, which
    keeps the schema identical for PostgreSQL and for the SQLite database used by the test
    suite. Values are validated by the Python enum and by :func:`enum_check`, which adds the
    matching ``CHECK`` constraint so the database rejects unknown values as well.

    Args:
        enum_cls: Enumeration class.
        length: Maximum stored value length.

    Returns:
        Configured SQLAlchemy ``Enum`` type.
    """
    from sqlalchemy import Enum as SAEnum

    return SAEnum(
        enum_cls,
        native_enum=False,
        length=length,
        values_callable=enum_values,
        validate_strings=True,
    )


def enum_check(column: str, enum_cls: type[Enum], *, nullable: bool = False) -> Any:
    """Build a ``CHECK`` constraint that restricts a column to enum values.

    Args:
        column: Column name inside the table.
        enum_cls: Enumeration with the allowed values.
        nullable: Whether ``NULL`` is allowed in addition to the listed values.

    Returns:
        SQLAlchemy ``CheckConstraint``.
    """
    from sqlalchemy import CheckConstraint

    allowed = ", ".join(f"'{member.value}'" for member in enum_cls)
    condition = f"{column} IN ({allowed})" if not nullable else f"{column} IS NULL OR {column} IN ({allowed})"
    return CheckConstraint(condition, name=f"{column}_valid")
