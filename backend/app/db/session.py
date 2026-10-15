"""Database engine and session management."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def _build_engine(url: str) -> Engine:
    """Create a SQLAlchemy engine with options suitable for the given dialect.

    Args:
        url: SQLAlchemy database URL.

    Returns:
        Configured engine.
    """
    kwargs: dict[str, object] = {"echo": settings.sql_echo, "future": True, "pool_pre_ping": True}
    if url.startswith("sqlite"):
        # FastAPI TestClient runs the app from a worker thread, so SQLite must allow that.
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(url, **kwargs)


engine: Engine = _build_engine(settings.database_url)

SessionLocal: sessionmaker[Session] = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session.

    Yields:
        Open SQLAlchemy session; rolled back and closed automatically.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
