"""Service health endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["Сервис"])


@router.get("/health", summary="Проверка работоспособности")
def health() -> dict[str, str]:
    """Return service status and version.

    Returns:
        Mapping with ``status``, ``version`` and ``environment``.
    """
    return {
        "status": "ok",
        "version": settings.app_version,
        "environment": settings.environment,
    }
