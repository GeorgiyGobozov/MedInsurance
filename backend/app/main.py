"""FastAPI application factory and OpenAPI configuration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import (
    auth,
    claims,
    health,
    notifications,
    organizations,
    policies,
    registries,
    reports,
)
from app.core.config import settings
from app.core.exceptions import register_exception_handlers

API_DESCRIPTION = """
**MedInsurance** — веб-система обработки страховых случаев по добровольному
медицинскому страхованию (ДМС). 

Система ведёт полисы и застрахованных лиц, принимает заявки на медицинские услуги,
проверяет полис, проводит медицинскую экспертизу, согласует сумму и формирует реестры
оплаты медицинским организациям.

### Сквозной процесс
1. Пациент создаёт и отправляет заявку.
2. Оператор проверяет полис и лимиты покрытия.
3. Врач-эксперт выносит медицинское заключение.
4. Финансист согласует сумму и тип оплаты.
5. Заявка попадает в реестр медицинской организации; реестр выгружается в Excel.

### Авторизация
1. Выполните `POST /auth/login` (form-urlencoded: `username` = email, `password`).
2. Нажмите **Authorize** и вставьте `access_token` (или укажите `Bearer <token>`).
3. Время жизни токена — 1 час.

### Роли и доступ
| Раздел | patient | operator | doctor | financier | admin |
|---|---|---|---|---|---|
| Свои заявки | ✔ | ✔ | ✔ | ✔ | ✔ |
| Очередь проверки полиса | — | ✔ | — | — | ✔ |
| Медицинская экспертиза | — | — | ✔ | — | ✔ |
| Финансовое согласование | — | — | — | ✔ | ✔ |
| Реестры и экспорт | — | — | — | ✔ | ✔ |
| Справочник полисов | — | чтение | — | — | ✔ |
| Пользователи и организации | — | — | — | — | ✔ |
"""

TAGS_METADATA: list[dict[str, str]] = [
    {"name": "Сервис", "description": "Проверка доступности API."},
    {"name": "Аутентификация", "description": "Регистрация, вход по JWT, профиль и пользователи."},
    {"name": "Полисы", "description": "Справочник полисов ДМС и учёт лимитов покрытия."},
    {"name": "Заявки", "description": "Полный жизненный цикл заявки, документы и комментарии."},
    {"name": "Уведомления", "description": "Внутренние уведомления о смене статуса."},
    {"name": "Медицинские организации", "description": "Справочник клиник для заявок и реестров."},
    {"name": "Реестры", "description": "Формирование реестров оплаты и экспорт в Excel."},
    {"name": "Отчётность", "description": "Сводные показатели для рабочего стола и аналитики."},
]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Application lifespan hook.

    Table creation is delegated to Alembic (``alembic upgrade head``) so the schema is
    versioned identically in Docker, CI and local development.
    """
    yield


def create_app() -> FastAPI:
    """Build the FastAPI application.

    Returns:
        Configured application instance.
    """
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=API_DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
        contact={"name": "MedInsurance team", "email": "team@medinsurance.example.com"},
        license_info={"name": "MIT"},
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(policies.router)
    application.include_router(claims.router)
    application.include_router(notifications.router)
    application.include_router(organizations.router)
    application.include_router(registries.router)
    application.include_router(reports.router)

    @application.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        """Return a small index payload for manual smoke checks."""
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
        }

    return application


app: FastAPI = create_app()
