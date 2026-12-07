Этот документ является обязательным руководством для ИИ-ассистента при работе с данным репозиторием. Любое изменение в коде должно соответствовать изложенным ниже правилам.

## 1. Протокол внесения изменений
Перед генерацией любого кода ассистент должен:
1. **Актуализировать Repository Map**: Показать текущую структуру файлов и место новых изменений.
2. **Обновить CHANGELOG.md**: Зафиксировать версию, тип изменения (Added, Changed, Fixed) и краткое описание.
3. **Обеспечить атомарность**: Одно изменение — один функциональный блок. Не смешивать рефакторинг и добавление фич.
4. **Обновить Postman-коллекцию**: Если изменения затрагивают API, обновить `MedInsurance.postman_collection.json`.

## 2. Карта репозитория (Repository Map)
*Обязательно обновляй этот блок при добавлении/удалении файлов.*

```text
.
├── MASTER.md                          # правила работы с репозиторием
├── README.md                          # описание проекта, запуск, роли, API
├── CHANGELOG.md                       # история изменений (v1.0.0 = сквозной процесс)
├── TECHDEBT.md                        # отложенные задачи с обоснованием
├── MedInsurance.postman_collection.json
├── docker-compose.yml
├── .env.example
├── docs/
│   ├── generate_docs.py               # генератор отчёта и сценария Спринта 1
│   ├── generate_backend_doc.py
│   ├── generate_frontend_doc.py
│   └── *.docx                         # отчёты и документация Спринта 1
│
├── backend/
│   ├── Dockerfile                     # образ API (python:3.12-slim)
│   ├── Dockerfile.vercel              # образ для serverless-развёртывания
│   ├── .dockerignore
│   ├── docker-entrypoint.sh           # ожидание БД + alembic upgrade + uvicorn
│   ├── requirements.txt               # runtime-зависимости
│   ├── requirements-dev.txt           # + pytest, pytest-cov, httpx
│   ├── pytest.ini
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       ├── 0001_initial_schema.py          # 9 таблиц + сид ролей
│   │       └── 0002_workflow_and_notifications.py  # workflow + уведомления
│   ├── app/
│   │   ├── main.py                    # FastAPI, OpenAPI, CORS, error handlers
│   │   ├── core/
│   │   │   ├── config.py              # Settings (env, JWT, CORS, uploads)
│   │   │   ├── security.py            # bcrypt, JWT encode/decode
│   │   │   └── exceptions.py          # AppError и наследники + handlers
│   │   ├── db/
│   │   │   ├── base.py                # Base, TimestampMixin, enum helpers
│   │   │   └── session.py             # engine, SessionLocal, get_db
│   │   ├── models/
│   │   │   ├── enums.py               # RoleCode, ClaimStatus, PaymentType, ...
│   │   │   ├── user.py                # Role, User, MedicalOrganization
│   │   │   ├── policy.py              # Policy
│   │   │   ├── claim.py               # Claim, ClaimStatusHistory, ClaimFile
│   │   │   ├── notification.py        # Notification
│   │   │   └── payment.py             # Payment, PaymentRegistry
│   │   ├── schemas/
│   │   │   ├── common.py              # Page[T], MessageResponse
│   │   │   ├── user.py                # UserCreate/Read, TokenResponse
│   │   │   ├── policy.py
│   │   │   ├── claim.py               # заявки, действия, файлы
│   │   │   ├── notification.py
│   │   │   ├── organization.py
│   │   │   ├── registry.py
│   │   │   └── report.py
│   │   ├── services/
│   │   │   ├── auth_service.py        # регистрация, логин, каталог users
│   │   │   ├── policy_service.py
│   │   │   ├── claim_service.py       # workflow заявок, очереди, история
│   │   │   ├── file_service.py        # загрузка и выдача документов
│   │   │   ├── notification_service.py
│   │   │   ├── organization_service.py
│   │   │   ├── registry_service.py    # реестры и экспорт XLSX
│   │   │   └── report_service.py      # агрегаты дашборда
│   │   └── api/
│   │       ├── deps.py                # get_current_user, require_role
│   │       └── routers/
│   │           ├── health.py
│   │           ├── auth.py            # /auth/register|login|me|users
│   │           ├── policies.py
│   │           ├── claims.py          # заявки, действия, файлы
│   │           ├── notifications.py
│   │           ├── organizations.py
│   │           ├── registries.py
│   │           └── reports.py
│   ├── scripts/
│   │   ├── __init__.py
│   │   └── seed_demo.py               # операционные данные (--reset)
│   └── tests/
│       ├── conftest.py                # SQLite-БД на тест, фабрики, JWT
│       ├── test_auth.py
│       ├── test_rbac.py
│       ├── test_health.py             # health, OpenAPI
│       ├── test_policies.py
│       ├── test_claims.py
│       ├── test_workflow.py           # сквозной процесс, реестры, отчёты
│       ├── test_directory.py
│       ├── test_constraints.py
│       ├── test_config.py
│       └── test_services.py
│
└── frontend/
    ├── Dockerfile                     # node build → nginx
    ├── Dockerfile.vercel
    ├── .dockerignore
    ├── nginx.conf                     # SPA fallback + прокси API
    ├── package.json
    ├── pnpm-lock.yaml
    ├── pnpm-workspace.yaml            # nodeLinker: hoisted
    ├── .npmrc
    ├── .env.example
    ├── eslint.config.js
    ├── .prettierrc.json
    ├── .prettierignore
    ├── vitest.config.ts
    ├── tsconfig.json
    ├── vite.config.ts
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx                    # lazy-маршруты, guard'ы
        ├── types.ts                   # типы API (зеркало Pydantic)
        ├── vite-env.d.ts
        ├── api/
        │   ├── client.ts              # axios, JWT, ошибки
        │   ├── cancel.ts
        │   ├── auth.ts
        │   ├── policies.ts
        │   ├── claims.ts              # заявки, действия, файлы
        │   ├── notifications.ts
        │   ├── organizations.ts
        │   ├── registries.ts
        │   ├── reports.ts
        │   └── __tests__/client.test.ts
        ├── auth/
        │   ├── AuthContext.tsx
        │   ├── context.ts
        │   ├── ProtectedRoute.tsx
        │   ├── roles.ts               # подписи, форматтеры, ROLE_HOME
        │   └── __tests__/ProtectedRoute.test.tsx
        ├── layout/
        │   └── AppLayout.tsx          # sidebar, header, уведомления
        ├── shared/
        │   ├── ErrorBoundary.tsx
        │   ├── Modal.tsx
        │   ├── StatusBadge.tsx
        │   ├── StatCard.tsx
        │   ├── NotificationBell.tsx
        │   ├── Icon.tsx
        │   ├── EmptyState.tsx
        │   ├── claimNumber.ts
        │   └── useDebouncedValue.ts
        ├── test/
        │   └── setup.ts
        ├── pages/
        │   ├── LoginPage.tsx
        │   ├── RegisterPage.tsx
        │   ├── DashboardPage.tsx
        │   ├── PoliciesPage.tsx
        │   ├── ClaimsPage.tsx
        │   ├── ClaimFormPage.tsx
        │   ├── claimFormValidation.ts
        │   ├── ClaimDetailPage.tsx    # карточка, действия по ролям, история
        │   ├── RegistriesPage.tsx
        │   ├── ReportsPage.tsx
        │   ├── UsersPage.tsx
        │   ├── OrganizationsPage.tsx
        │   ├── NotFoundPage.tsx
        │   └── __tests__/claimFormValidation.test.ts
        └── styles/
            └── global.css             # дизайн-токены и компоненты
```

Пакеты Python содержат `__init__.py`; в дереве они опущены для читаемости. Служебные
каталоги (`.venv/`, `node_modules/`, `dist/`, кеши тестов) в карту не входят.
## 3. Стандарты кодирования (Python)
Стиль: Строгое соответствие PEP 8.

Типизация: Обязательное использование Type Hints (typing) для всех функций и методов.

Документация: - Google Style Docstrings для всех публичных методов.

Комментарии "почему", а не "что" (для сложной логики).

Обработка ошибок: Использование кастомных исключений вместо общих Exception.

## 4. Требования к тестированию
Любая новая функция должна сопровождаться Unit-тестом в папке tests/.

Инструмент: pytest.

Тесты должны проверять:

Успешное выполнение (Happy path).

Граничные значения.

Ошибочные входные данные (обработка исключений).

## 5. Тестирование API (Postman)
Все изменения, затрагивающие API (добавление, изменение, удаление эндпоинтов), должны быть отражены в Postman-коллекции `MedInsurance.postman_collection.json`.

Коллекция должна содержать:
- Актуальные примеры запросов для всех эндпоинтов.
- Для эндпоинтов, требующих авторизации, должна быть настроена работа с переменными для автоматического использования JWT-токена.

## 6. Формат ответа для ассистента
При получении задачи на доработку, отвечай в следующем порядке:

Status: Краткий анализ задачи.

Updated Repository Map: Дерево проекта с учетом изменений.

Code: Блоки кода с указанием путей к файлам.

Test Run: Команда для запуска тестов и ожидаемый результат.
