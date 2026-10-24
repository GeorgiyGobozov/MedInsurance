"""Генерация подробной документации backend-части MedInsurance (docx).

Документ описывает архитектуру, модель данных, справочник API, безопасность, тестирование
и эксплуатацию backend-инкремента v0.1.

Запуск::

    python docs/generate_backend_doc.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from generate_docs import (  # noqa: E402
    DOCS_DIR,
    GROUP,
    MUTED,
    REPORT_DATE,
    REPORT_YEAR,
    SUPERVISOR,
    TEAM,
    _page_number_footer,
    _running_header,
    bullets,
    callout,
    code,
    heading,
    page_break,
    para,
    setup_document,
    table,
)

DOC_CODE = "MED-INS-S1-BE-1.0"
FILE_NAME = f"Документация_Backend_{REPORT_DATE.replace('.', '-')}.docx"


def title_page(document) -> None:
    """Титульная страница технической документации."""
    for line in (
        "МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РФ",
        "ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ УЧРЕЖДЕНИЕ",
        "ВЫСШЕГО ОБРАЗОВАНИЯ «ЛИПЕЦКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»",
        "Институт компьютерных наук",
        "Кафедра автоматизированных систем управления",
    ):
        para(document, line, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)

    for _ in range(3):
        para(document, "", space_after=6)

    para(document, "ДОКУМЕНТАЦИЯ", size=28, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         color=None, space_after=4)
    para(document, "Backend-сервис MedInsurance", size=20, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    para(
        document,
        "Архитектура, модель данных, справочник API, безопасность и эксплуатация",
        size=11.5,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color=MUTED,
        space_after=22,
    )

    meta_rows = [
        ["Документ", DOC_CODE],
        ["Компонент", "Backend API (FastAPI) и слой данных"],
        ["Версия продукта", "0.1.0 (инкремент v0.1, Спринт 1)"],
        ["Дата", REPORT_DATE],
        ["Версия документа", "1.0"],
        ["Статус", "Актуально для инкремента v0.1"],
    ]
    table(document, ["Параметр", "Значение"], meta_rows, [4.5, 12.5], font_size=10)

    team_rows = [
        ["Backend / DevOps", "Роман, Георгий"],
        ["Тимлид, Product Owner", "Георгий"],
        ["Группа", GROUP],
        ["Руководитель", SUPERVISOR],
    ]
    table(document, ["Роль", "Состав"], team_rows, [4.5, 12.5], font_size=10)

    para(document, "", space_after=26)
    para(document, f"Липецк, {REPORT_YEAR}", size=11, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=4)
    para(document, f"Команда: {TEAM}", size=9, align=WD_ALIGN_PARAGRAPH.CENTER, color=MUTED)


def endpoint(
    document,
    method: str,
    path: str,
    access: str,
    description: str,
    *,
    params: list[list[str]] | None = None,
    body: str | None = None,
    body_note: str | None = None,
    response: str | None = None,
    errors: list[str] | None = None,
) -> None:
    """Оформить один эндпоинт: заголовок, доступ, параметры, примеры, ошибки."""
    heading(document, f"{method} {path}", 2)
    para(document, f"Доступ: {access}", size=9.5, italic=True, color=MUTED, space_after=3)
    para(document, description)

    if params:
        para(document, "Параметры:", bold=True, size=10.5, space_after=2)
        table(
            document,
            ["Параметр", "Тип", "Обязательный", "Описание"],
            params,
            [3.4, 2.9, 2.7, 8.0],
            font_size=8.8,
            center_columns=(2,),
        )

    if body:
        if body_note:
            para(document, body_note, size=10, italic=True)
        para(document, "Тело запроса:", bold=True, size=10.5, space_after=2)
        code(document, body)

    if response:
        para(document, "Ответ:", bold=True, size=10.5, space_after=2)
        code(document, response)

    if errors:
        para(document, "Возможные ответы: " + "; ".join(errors), size=9.5, color=MUTED)


def build() -> Path:
    """Собрать документ и вернуть путь к нему."""
    document = setup_document(
        "Документация backend-сервиса MedInsurance (v0.1)",
        "Архитектура, модель данных, API, безопасность и эксплуатация",
    )
    _running_header(document.sections[0], f"MedInsurance · Backend · {DOC_CODE} · {REPORT_DATE}")
    _page_number_footer(document.sections[0], "— ")

    title_page(document)
    page_break(document)

    # ---------------------------------------------------------------- contents
    heading(document, "Содержание", 1)
    for item in (
        "1. Назначение документа и область действия",
        "2. Продукт и границы инкремента",
        "3. Технологический стек и зависимости",
        "4. Архитектура приложения",
        "5. Структура проекта backend",
        "6. Конфигурация и переменные окружения",
        "7. Запуск, миграции и демонстрационные данные",
        "8. Модель данных",
        "9. Справочник API",
        "10. Аутентификация и авторизация",
        "11. Обработка ошибок и валидация",
        "12. Сервисный слой: бизнес-правила",
        "13. Тестирование и покрытие",
        "14. Безопасность",
        "15. Производительность и масштабирование",
        "16. Качество кода и соглашения",
        "17. Технический долг и план развития",
        "Приложение A. Перечень файлов backend",
        "Приложение B. Переменные окружения",
        "Приложение C. Сводка кодов ошибок",
        "Приложение D. Диагностика типовых проблем",
        "Приложение E. Чек-лист code review",
    ):
        para(document, item, size=11.5, space_after=3)

    page_break(document)

    # ------------------------------------------------------------------ 1
    heading(document, "1. Назначение документа и область действия", 1)
    para(
        document,
        "Документ описывает backend-часть системы MedInsurance в объёме инкремента v0.1: "
        "архитектуру, схему базы данных, контракт HTTP API, правила аутентификации и "
        "авторизации, обработку ошибок, тесты и приёмы эксплуатации. Он адресован разработчикам "
        "команды и ревьюеру: по нему можно поднять сервис с нуля, добавить эндпоинт, не нарушив "
        "существующие правила, и понять, где именно менять код при развитии продукта.",
    )
    table(
        document,
        ["Что описывается", "Что не входит в документ"],
        [
            ["Backend API, слой данных, миграции, конфигурация, тесты",
             "Пользовательский интерфейс — отдельный документ по frontend"],
            ["Реализованное поведение инкремента v0.1",
             "Будущие функции Спринтов 2–3 (описаны только точки расширения)"],
            ["Локальный запуск и Docker Compose",
             "Развёртывание в промышленной среде, CI/CD, мониторинг"],
            ["Правила и соглашения команды",
             "Бизнес-обоснование продукта — в документации инициализации"],
        ],
        [8.5, 8.5],
        font_size=9.3,
    )

    # ------------------------------------------------------------------ 2
    heading(document, "2. Продукт и границы инкремента", 1)
    para(
        document,
        "MedInsurance — веб-система обработки страховых случаев по добровольному медицинскому "
        "страхованию. В ДМС страховая компания оплачивает счета медицинских организаций за "
        "услуги, оказанные застрахованным лицам; система не работает с выплатами по смерти, "
        "утрате трудоспособности и иным рисковым событиям.",
    )
    para(
        document,
        "Инкремент v0.1 закрывает фундамент: учётные записи и вход по JWT, пять ролей, "
        "справочник полисов, создание и правка черновика заявки, аудит изменений и "
        "документированный API. Финансовый блок представлен моделями-заготовками, чтобы "
        "Спринт 3 не выполнял деструктивных миграций.",
    )
    table(
        document,
        ["Реализовано в v0.1", "Отложено"],
        [
            ["Регистрация пациента, вход, JWT, профиль, справочник пользователей",
             "Refresh-токены, блокировка перебора паролей, восстановление пароля"],
            ["RBAC на пять ролей, защита роутов и объектов",
             "Очереди заявок по ролям (Спринт 2)"],
            ["Схема БД из 9 таблиц, миграции, мягкое удаление полисов",
             "Загрузка файлов заявки (Спринт 2)"],
            ["CRUD полисов, лимиты покрытия, поиск и пагинация",
             "Тарифы и программы ДМС (Спринт 3)"],
            ["Черновик заявки, номер, история изменений, проверка владельца",
             "Отправка заявки, проверка полиса, медэкспертиза (Спринт 2)"],
            ["Swagger с описанием предметной области и матрицей доступа",
             "Финанализ, оплаты, реестры, экспорт Excel, дашборд (Спринт 3)"],
        ],
        [8.5, 8.5],
        font_size=9.3,
    )

    # ------------------------------------------------------------------ 3
    heading(document, "3. Технологический стек и зависимости", 1)
    para(
        document,
        "Стек зафиксирован в документации инициализации. Версии закреплены в "
        "requirements.txt (runtime) и requirements-dev.txt (тесты), чтобы окружение было "
        "воспроизводимым.",
    )
    table(
        document,
        ["Компонент", "Версия", "Роль в системе"],
        [
            ["Python", "3.12", "Язык backend"],
            ["FastAPI", "0.115.6", "HTTP-слой, валидация, OpenAPI"],
            ["Starlette (транзитивно)", "0.41.3", "ASGI-ядро"],
            ["Uvicorn[standard]", "0.34.0", "ASGI-сервер"],
            ["SQLAlchemy", "2.0.36", "ORM и работа с транзакциями"],
            ["Alembic", "1.14.0", "Версионирование схемы"],
            ["PostgreSQL", "16", "Продуктивная СУБД"],
            ["psycopg[binary]", "3.2.3", "Драйвер PostgreSQL 3-го поколения"],
            ["Pydantic", "2.10.4", "Схемы запросов и ответов"],
            ["pydantic-settings", "2.7.1", "Конфигурация из окружения"],
            ["email-validator", "2.2.0", "Валидация email"],
            ["Passlib + bcrypt", "1.7.4 / 4.0.1", "Хеширование паролей"],
            ["PyJWT", "2.10.1", "Подпись и проверка JWT"],
            ["python-multipart", "0.0.20", "Формы (OAuth2 password flow)"],
            ["pytest / pytest-cov", "8.3.4 / 6.0.0", "Тесты и покрытие"],
            ["httpx", "0.28.1", "Транспорт для TestClient"],
        ],
        [4.6, 3.2, 9.2],
        font_size=9.0,
    )
    callout(
        document,
        "Почему именно эти версии",
        "FastAPI 0.115 и Pydantic 2.10 — актуальная совместимая пара с поддержкой Python 3.12; "
        "bcrypt пришлось закрепить на 4.0.1, потому что более новые версии несовместимы с "
        "Passlib 1.7.4 (Passlib обращается к удалённому атрибуту модуля).",
    )

    # ------------------------------------------------------------------ 4
    heading(document, "4. Архитектура приложения", 1)
    para(
        document,
        "Приложение разделено на слои. Маршруты отвечают только за транспорт и объявление "
        "доступа, бизнес-правила сосредоточены в сервисах, доступ к данным — в моделях "
        "SQLAlchemy. Такое разделение соответствует нефункциональному требованию "
        "сопровождаемости и позволяет тестировать правила без HTTP-слоя.",
    )
    code(
        document,
        "HTTP-запрос\n"
        "   │\n"
        "   ├─ api/routers/*.py      маршрут: параметры, зависимости доступа, код ответа\n"
        "   │        │\n"
        "   │        ├─ api/deps.py  get_current_user, require_role(token → User)\n"
        "   │        │\n"
        "   ├─ schemas/*.py          валидация входа и сериализация выхода (Pydantic)\n"
        "   │\n"
        "   ├─ services/*.py         бизнес-правила, проверки, транзакции (commit/rollback)\n"
        "   │        │\n"
        "   └─ models/*.py           ORM-модели и связи  ──►  PostgreSQL\n"
        "            │\n"
        "            └─ db/session.py  engine, SessionLocal, get_db\n",
    )
    table(
        document,
        ["Слой", "Модули", "Ответственность", "Чего здесь быть не должно"],
        [
            ["Транспорт", "api/routers", "Разбор параметров, коды ответов, объявление ролей",
             "SQL-запросов и бизнес-правил"],
            ["Доступ", "api/deps.py", "Разбор JWT, загрузка пользователя, проверка роли",
             "Правил владения объектами"],
            ["Контракт", "schemas", "Валидация, нормализация, формат ответа",
             "Обращений к БД"],
            ["Домен", "services", "Проверки, нумерация, история, soft delete, транзакции",
             "Знаний об HTTP-кодах (только доменные исключения)"],
            ["Данные", "models, db", "Схема, ограничения, сессии", "Бизнес-логики"],
            ["Ядро", "core", "Конфигурация, JWT, хеширование, исключения", "Зависимостей от БД"],
        ],
        [2.4, 3.2, 7.0, 4.4],
        font_size=8.8,
    )
    heading(document, "4.1. Путь запроса на примере POST /claims", 2)
    bullets(
        document,
        [
            "Uvicorn принимает запрос и передаёт его в FastAPI-приложение (app.main:app).",
            "Зависимость get_db открывает сессию SQLAlchemy; ошибки приведут к откату.",
            "Зависимость require_role(patient) извлекает Bearer-токен, декодирует JWT, загружает "
            "пользователя и проверяет роль — иначе 401/403.",
            "Схема ClaimCreate валидирует JSON: типы, длины, неотрицательная сумма; при ошибке "
            "FastAPI вернёт 422 с деталями полей.",
            "claim_service.create_draft проверяет, что полис принадлежит автору, создаёт заявку, "
            "присваивает номер и пишет запись в историю.",
            "Сервис фиксирует транзакцию; роутер возвращает ClaimDetail со статусом 201.",
            "Ответ сериализуется схемой ClaimDetail, вложенные объекты (полис, автор, история) "
            "подгружаются в рамках открытой сессии.",
        ],
        numbered=True,
    )

    # ------------------------------------------------------------------ 5
    heading(document, "5. Структура проекта backend", 1)
    code(
        document,
        "backend/\n"
        "├── app/\n"
        "│   ├── main.py               фабрика FastAPI, OpenAPI, CORS, обработчики ошибок\n"
        "│   ├── core/\n"
        "│   │   ├── config.py         Settings (env + .env), NoDecode для CORS_ORIGINS\n"
        "│   │   ├── security.py       bcrypt, JWT create/decode, лимит 72 байта\n"
        "│   │   └── exceptions.py     AppError и наследники, единый JSON-ответ\n"
        "│   ├── db/\n"
        "│   │   ├── base.py           Base, TimestampMixin, enum_type, enum_check\n"
        "│   │   └── session.py        engine, SessionLocal, get_db\n"
        "│   ├── models/\n"
        "│   │   ├── enums.py          5 перечислений предметной области\n"
        "│   │   ├── user.py           User, Role, MedicalOrganization\n"
        "│   │   ├── policy.py         Policy, расчёт остатка лимита\n"
        "│   │   ├── claim.py          Claim, ClaimStatusHistory, ClaimFile\n"
        "│   │   └── payment.py        Payment, PaymentRegistry (заготовки Спринта 3)\n"
        "│   ├── schemas/              common (Page), user, policy, claim\n"
        "│   ├── services/             auth_service, policy_service, claim_service\n"
        "│   └── api/\n"
        "│       ├── deps.py           get_current_user, require_role\n"
        "│       └── routers/          health, auth, policies, claims\n"
        "├── alembic/\n"
        "│   ├── env.py                метаданные, URL из настроек, batch для SQLite\n"
        "│   └── versions/0001_initial_schema.py\n"
        "├── scripts/seed_demo.py      демо-данные (идемпотентно, --reset)\n"
        "├── tests/                    conftest + 9 файлов тестов (137 проверок)\n"
        "├── requirements.txt, requirements-dev.txt, pytest.ini, alembic.ini\n"
        "├── Dockerfile, docker-entrypoint.sh, .dockerignore, .env.example\n",
    )

    # ------------------------------------------------------------------ 6
    heading(document, "6. Конфигурация и переменные окружения", 1)
    para(
        document,
        "Настройки описаны классом Settings (pydantic-settings). Значения читаются из "
        "переменных окружения, затем из файла .env в рабочем каталоге, затем используются "
        "значения по умолчанию. Имена переменных нечувствительны к регистру.",
    )
    table(
        document,
        ["Параметр", "Переменная", "По умолчанию", "Назначение"],
        [
            ["app_name", "APP_NAME", "MedInsurance API", "Заголовок Swagger"],
            ["app_version", "APP_VERSION", "0.1.0", "Версия в OpenAPI и /health"],
            ["environment", "ENVIRONMENT", "local", "Маркер среды (local / docker / test)"],
            ["database_url", "DATABASE_URL",
             "postgresql+psycopg://dms:dms@localhost:5432/dms", "Подключение SQLAlchemy"],
            ["jwt_secret_key", "JWT_SECRET_KEY", "change-me-…", "Секрет подписи (менять в бою)"],
            ["jwt_algorithm", "JWT_ALGORITHM", "HS256", "Алгоритм подписи"],
            ["access_token_expire_minutes", "ACCESS_TOKEN_EXPIRE_MINUTES", "60", "Время жизни JWT"],
            ["cors_origins", "CORS_ORIGINS", "5173/8080", "Список origin через запятую"],
            ["allow_public_role_selection", "ALLOW_PUBLIC_ROLE_SELECTION", "false",
             "Разрешить выбор роли при регистрации"],
            ["sql_echo", "SQL_ECHO", "false", "Логирование SQL-запросов"],
        ],
        [4.6, 5.4, 4.2, 2.8],
        font_size=8.4,
    )
    callout(
        document,
        "Особенность CORS_ORIGINS",
        "pydantic-settings по умолчанию пытается разобрать сложные типы (списки) как JSON ещё до "
        "валидаторов. Поэтому поле помечено NoDecode и разбирается вручную: строка "
        "«http://a,http://b» превращается в список из двух элементов. Это поведение закреплено "
        "тестами tests/test_config.py — без него контейнер падал на старте.",
    )
    para(
        document,
        "Файл .env.example содержит готовый шаблон для локального запуска; для Docker Compose "
        "используется корневой .env, из которого подставляются POSTGRES_* и JWT_SECRET_KEY. "
        "Секреты в репозиторий не коммитятся.",
    )

    # ------------------------------------------------------------------ 7
    heading(document, "7. Запуск, миграции и демонстрационные данные", 1)
    heading(document, "7.1. Локальный запуск", 2)
    code(
        document,
        "cd backend\n"
        "python -m venv .venv && .venv\\Scripts\\activate      # Linux/macOS: source .venv/bin/activate\n"
        "pip install -r requirements-dev.txt\n"
        "copy .env.example .env                              # Linux/macOS: cp\n"
        "alembic upgrade head\n"
        "python -m scripts.seed_demo\n"
        "uvicorn app.main:app --reload --port 8000",
    )
    heading(document, "7.2. Запуск в Docker Compose", 2)
    code(
        document,
        "cp .env.example .env\n"
        "docker compose up --build -d\n"
        "docker compose exec backend python -m scripts.seed_demo\n"
        "docker compose logs -f backend",
    )
    para(
        document,
        "Контейнер backend при старте выполняет docker-entrypoint.sh: ждёт доступности "
        "PostgreSQL (до 30 попыток по 2 секунды), применяет alembic upgrade head и только затем "
        "запускает Uvicorn. Это исключает гонку «API поднялся раньше базы».",
    )
    heading(document, "7.3. Миграции", 2)
    table(
        document,
        ["Команда", "Назначение"],
        [
            ["alembic upgrade head", "Применить все миграции"],
            ["alembic downgrade base", "Откатить схему до пустой базы"],
            ["alembic current", "Показать текущую ревизию"],
            ["alembic history", "Список ревизий"],
            ["alembic check", "Проверить, что модели и схема не разошлись"],
            ["alembic revision --autogenerate -m \"…\"", "Сгенерировать новую миграцию"],
            ["alembic upgrade head --sql", "Сгенерировать DDL offline (проверка для PostgreSQL)"],
        ],
        [6.4, 10.6],
        font_size=9.3,
    )
    para(
        document,
        "Миграция 0001 создаёт 9 таблиц и заполняет справочник ролей. ENUM хранятся как "
        "VARCHAR + CHECK (native_enum=False), поэтому одна и та же ревизия применяется и к "
        "PostgreSQL, и к SQLite. Обратимость проверена: upgrade → downgrade base → upgrade.",
    )
    heading(document, "7.4. Демонстрационные данные", 2)
    para(
        document,
        "seed_demo.py создаёт по одному пользователю на роль (пароль Passw0rd!), медицинскую "
        "организацию, два полиса (действующий и истёкший) и черновик заявки. Скрипт идемпотентен: "
        "повторный запуск обновляет записи, а не дублирует их; флаг --reset удаляет демо-данные "
        "перед повторным заполнением (порядок удаления: заявки → полисы → пользователи).",
    )

    # ------------------------------------------------------------------ 8
    heading(document, "8. Модель данных", 1)
    para(
        document,
        "Схема нормализована: пользователи, роли-справочник, полисы, заявки, история изменений и "
        "файлы; финансовый блок вынесен в отдельные таблицы-заготовки. Все таблицы имеют "
        "первичный ключ id (SERIAL), временные метки created_at/updated_at и, где нужно, "
        "ограничения целостности на уровне БД.",
    )
    code(
        document,
        "roles 1───* users 1───* policies 1───* claims 1───* claim_status_history\n"
        "                    │                     │\n"
        "                    │                     ├──* claim_files\n"
        "                    │                     ├──* payments *──1 payment_registry\n"
        "                    └──* claims           └──1 medical_organizations\n",
    )

    models = [
        (
            "8.1. roles — справочник ролей",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["code", "VARCHAR(20), UNIQUE, NOT NULL", "patient / operator / doctor / financier / admin"],
                ["title", "VARCHAR(100), NOT NULL", "Название для интерфейса"],
                ["description", "TEXT", "Пояснение роли"],
            ],
            "Заполняется миграцией 0001; источником истины для доступа остаётся users.role.",
        ),
        (
            "8.2. users — учётные записи",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["email", "VARCHAR(255), UNIQUE INDEX, NOT NULL", "Логин, хранится в нижнем регистре"],
                ["full_name", "VARCHAR(255), NOT NULL", "ФИО, пробелы нормализуются"],
                ["hashed_password", "VARCHAR(255), NOT NULL", "bcrypt-хеш, пароль не хранится"],
                ["role", "VARCHAR(20) + CHECK, NOT NULL, INDEX", "Одна из пяти ролей"],
                ["is_active", "BOOLEAN, NOT NULL", "Отключение без удаления"],
                ["created_at / updated_at", "TIMESTAMPTZ, NOT NULL", "Метки времени"],
            ],
            "CHECK допускает только значения перечисления RoleCode.",
        ),
        (
            "8.3. policies — полисы ДМС",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["number", "VARCHAR(32), UNIQUE INDEX, NOT NULL", "Номер, нормализуется в верхний регистр"],
                ["patient_id", "INTEGER, FK → users, INDEX", "Застрахованное лицо (ON DELETE RESTRICT)"],
                ["program_name", "VARCHAR(150), NOT NULL", "Программа ДМС"],
                ["insurance_company", "VARCHAR(150), NOT NULL", "Страховая компания"],
                ["valid_from / valid_to", "DATE, NOT NULL", "Срок действия, CHECK valid_to ≥ valid_from"],
                ["coverage_limit", "NUMERIC(14,2), CHECK ≥ 0", "Лимит покрытия"],
                ["used_amount", "NUMERIC(14,2), DEFAULT 0, CHECK ≥ 0", "Использовано (обновит Спринт 3)"],
                ["status", "VARCHAR(20) + CHECK, NOT NULL", "ACTIVE / EXPIRED / BLOCKED"],
                ["comment", "TEXT", "Примечание администратора"],
                ["deleted_at", "TIMESTAMPTZ, NULL", "Мягкое удаление"],
            ],
            "Остаток лимита — вычисляемое свойство remaining_limit, в БД не хранится.",
        ),
        (
            "8.4. claims — заявки на медицинские услуги",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["number", "VARCHAR(32), UNIQUE INDEX, NOT NULL", "CLM-ГГГГ-NNNNNN"],
                ["author_id", "INTEGER, FK → users, INDEX", "Автор-пациент"],
                ["policy_id", "INTEGER, FK → policies, NULL", "Полис (может быть не выбран в черновике)"],
                ["medical_organization_id", "INTEGER, FK → medical_organizations, NULL", "Медорганизация"],
                ["service_description", "TEXT", "Описание услуги"],
                ["diagnosis", "VARCHAR(500)", "Диагноз МКБ-10"],
                ["requested_amount", "NUMERIC(14,2), NULL, CHECK ≥ 0", "Ожидаемая сумма"],
                ["payment_type", "VARCHAR(20), NULL + CHECK", "ADVANCE / ACTUAL — заготовка Спринта 3"],
                ["status", "VARCHAR(20) + CHECK, NOT NULL, INDEX", "Статус жизненного цикла"],
                ["comment", "TEXT", "Комментарий пациента"],
                ["submitted_at", "TIMESTAMPTZ, NULL", "Момент отправки (Спринт 2)"],
            ],
            "Временный номер TMP-… пишется при INSERT и заменяется деловым номером после flush.",
        ),
        (
            "8.5. claim_status_history — аудит изменений",
            [
                ["id", "SERIAL, PK", "Идентификатор записи"],
                ["claim_id", "INTEGER, FK → claims, INDEX, CASCADE", "Заявка"],
                ["user_id", "INTEGER, FK → users, NULL", "Автор изменения (SET NULL при удалении)"],
                ["from_status", "VARCHAR(20), NULL + CHECK", "Предыдущий статус"],
                ["to_status", "VARCHAR(20) + CHECK, NOT NULL", "Новый статус"],
                ["action", "VARCHAR(20) + CHECK, NOT NULL", "CREATED / UPDATED / STATUS_CHANGE / COMMENT"],
                ["comment", "TEXT", "Комментарий события"],
                ["created_at", "TIMESTAMPTZ, DEFAULT now()", "Момент события"],
            ],
            "Записи только добавляются; при удалении заявки удаляются каскадно.",
        ),
        (
            "8.6. claim_files — документы заявки (заготовка Спринта 2)",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["claim_id", "INTEGER, FK → claims, INDEX, CASCADE", "Заявка"],
                ["original_name", "VARCHAR(255), NOT NULL", "Имя файла пользователя"],
                ["stored_path", "VARCHAR(500), NOT NULL", "Путь в локальном хранилище"],
                ["content_type", "VARCHAR(100), NOT NULL", "MIME-тип"],
                ["size_bytes", "INTEGER, CHECK > 0", "Размер"],
                ["uploaded_by_id", "INTEGER, FK → users", "Загрузивший пользователь"],
            ],
            "Таблица создана заранее; эндпоинты загрузки появятся в Спринте 2.",
        ),
        (
            "8.7. medical_organizations — заготовка",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["name", "VARCHAR(255), NOT NULL", "Наименование"],
                ["inn", "VARCHAR(12), UNIQUE, NULL", "ИНН"],
                ["address", "VARCHAR(500)", "Адрес"],
                ["contact_email", "VARCHAR(255)", "Контакт"],
                ["is_active", "BOOLEAN, NOT NULL", "Активность"],
            ],
            "Используется заявками как ссылка; полноценный справочник — Спринт 3.",
        ),
        (
            "8.8. payments — заготовка оплат",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["claim_id", "INTEGER, FK → claims, INDEX", "Оплачиваемая заявка"],
                ["registry_id", "INTEGER, FK → payment_registry, NULL", "Реестр"],
                ["payment_type", "VARCHAR(20) + CHECK", "Авансовая / фактовая"],
                ["amount", "NUMERIC(14,2), CHECK ≥ 0", "Сумма"],
                ["status", "VARCHAR(20) + CHECK", "PLANNED / SENT / PAID / CANCELED"],
                ["paid_at", "TIMESTAMPTZ, NULL", "Дата оплаты"],
            ],
            "Логика оплат — Спринт 3; таблица нужна, чтобы миграции не были деструктивными.",
        ),
        (
            "8.9. payment_registry — заготовка реестров",
            [
                ["id", "SERIAL, PK", "Идентификатор"],
                ["number", "VARCHAR(32), UNIQUE INDEX", "Номер реестра"],
                ["medical_organization_id", "INTEGER, FK → medical_organizations", "Получатель"],
                ["payment_type", "VARCHAR(20) + CHECK", "Тип оплаты"],
                ["period_start / period_end", "DATE, CHECK period_end ≥ period_start", "Период"],
                ["status", "VARCHAR(20) + CHECK", "DRAFT / SENT / PAID"],
                ["total_amount", "NUMERIC(14,2), DEFAULT 0", "Итого по реестру"],
                ["created_by_id", "INTEGER, FK → users, NULL", "Финансист"],
            ],
            "Реестры формируются в Спринте 3.",
        ),
    ]

    for subtitle, rows, note in models:
        heading(document, subtitle, 2)
        table(document, ["Поле", "Тип и ограничения", "Назначение"], rows, [4.4, 7.0, 5.6],
              font_size=8.6)
        para(document, note, size=9.5, italic=True, color=MUTED)

    heading(document, "8.10. Статусная модель заявки", 2)
    table(
        document,
        ["Статус", "Смысл", "Кто переводит", "Спринт"],
        [
            ["DRAFT", "Черновик, доступен правке автором", "Пациент", "1"],
            ["SUBMITTED", "Отправлена, ожидает оператора", "Пациент", "2"],
            ["POLICY_CHECK_OK", "Полис подтверждён", "Оператор", "2"],
            ["MEDICAL_REVIEW", "На экспертизе", "Оператор", "2"],
            ["APPROVED", "Одобрена врачом-экспертом", "Врач-эксперт", "2"],
            ["REJECTED", "Отклонена с обязательной причиной", "Оператор / врач", "2"],
            ["FINANCE_REVIEW", "Финансовый анализ", "Финансист", "3"],
            ["PAID", "Оплачена медицинской организации", "Финансист", "3"],
        ],
        [3.6, 6.4, 4.2, 2.8],
        font_size=9.0,
    )
    para(
        document,
        "Правила переходов реализуются по мере появления спринтов; в v0.1 доступно только "
        "создание DRAFT и его правка. Проверка допустимости перехода и запись истории — "
        "обязательная часть каждого нового перехода.",
    )

    # ------------------------------------------------------------------ 9
    heading(document, "9. Справочник API", 1)
    para(
        document,
        "Базовый URL: http://localhost:8000. Полная интерактивная спецификация — /docs "
        "(Swagger UI) и /openapi.json. Все защищённые эндпоинты требуют заголовок "
        "Authorization: Bearer <JWT>; Swagger умеет авторизоваться кнопкой Authorize.",
    )
    heading(document, "9.1. Общие форматы", 2)
    para(
        document,
        "Списки возвращаются в конверте Page: items, total, page, size, pages. Ошибки — в "
        "конверте с detail (текст для пользователя), code (стабильный идентификатор для клиента) "
        "и details (дополнительные данные).",
    )
    code(
        document,
        "// Page<PolicyRead>\n"
        '{"items": [PolicyRead, ...], "total": 42, "page": 1, "size": 20, "pages": 3}\n\n'
        "// Ошибка\n"
        '{"detail": "Недостаточно прав: действие доступно ролям admin",\n'
        ' "code": "permission_denied", "details": {}}',
    )
    table(
        document,
        ["Схема", "Поля"],
        [
            ["UserRead", "id, email, full_name, role, is_active, created_at"],
            ["TokenResponse", "access_token, token_type, expires_in, user: UserRead"],
            ["PolicyRead", "id, number, patient_id, patient: UserShort, program_name, "
                           "insurance_company, valid_from, valid_to, coverage_limit, used_amount, "
                           "remaining_limit, status, comment, created_at, updated_at"],
            ["ClaimRead", "id, number, status, author_id, policy_id, medical_organization_id, "
                          "service_description, diagnosis, requested_amount, payment_type, "
                          "comment, submitted_at, created_at, updated_at"],
            ["ClaimDetail", "ClaimRead + author: UserShort, policy: PolicyRead, history: list"],
            ["ClaimHistoryRead", "id, claim_id, user_id, from_status, to_status, action, comment, "
                                 "created_at"],
        ],
        [3.6, 13.4],
        font_size=8.8,
    )

    endpoint(
        document, "GET", "/health", "без авторизации",
        "Проверка доступности. Используется healthcheck-ом контейнера и smoke-тестами.",
        response='200 {"status": "ok", "version": "0.1.0", "environment": "docker"}',
    )

    endpoint(
        document, "POST", "/auth/register", "без авторизации",
        "Регистрация нового пациента. Email приводится к нижнему регистру и проверяется на "
        "уникальность (без учёта регистра). Пароль хешируется bcrypt; роль по умолчанию patient. "
        "Если ALLOW_PUBLIC_ROLE_SELECTION=false, запрос с другой ролью отклоняется.",
        body=(
            '{\n  "email": "patient@example.com",\n  "password": "Passw0rd!",\n'
            '  "full_name": "Петров Пётр Петрович",\n  "role": "patient"\n}'
        ),
        response=(
            "201\n"
            '{"id": 6, "email": "patient@example.com", "full_name": "Петров Пётр Петрович",\n'
            ' "role": "patient", "is_active": true, "created_at": "2026-10-17T18:00:00Z"}'
        ),
        errors=["403 role_selection_forbidden", "409 email_already_exists", "422 ошибки полей"],
    )

    endpoint(
        document, "POST", "/auth/login", "без авторизации",
        "Аутентификация по OAuth2 Password Flow. Данные передаются формой "
        "(application/x-www-form-urlencoded), поле username содержит email. Возвращает JWT на "
        "60 минут и профиль пользователя.",
        body="username=patient@medinsurance.ru&password=Passw0rd!",
        body_note="Content-Type: application/x-www-form-urlencoded",
        response=(
            "200\n"
            '{"access_token": "eyJhbGciOiJIUzI1NiIs…", "token_type": "bearer",\n'
            ' "expires_in": 3600, "user": {"id": 5, "email": "patient@medinsurance.ru",\n'
            ' "role": "patient", …}}'
        ),
        errors=["401 invalid_credentials", "403 permission_denied (учётная запись отключена)"],
    )

    endpoint(
        document, "GET", "/auth/me", "любая авторизованная роль",
        "Профиль текущего пользователя по токену. Используется SPA при перезагрузке страницы "
        "для восстановления сессии.",
        response='200 {"id": 1, "email": "admin@medinsurance.ru", "role": "admin", …}',
        errors=["401 invalid_token", "403 permission_denied"],
    )

    endpoint(
        document, "GET", "/auth/users", "admin",
        "Справочник пользователей — нужен администратору, чтобы выбрать пациента при создании "
        "полиса. Поддерживает фильтр по роли и поиск по email или ФИО.",
        params=[
            ["page", "integer", "нет", "Номер страницы, по умолчанию 1"],
            ["size", "integer", "нет", "Размер страницы 1–100, по умолчанию 50"],
            ["role", "string", "нет", "Фильтр по роли (patient, operator, …)"],
            ["search", "string", "нет", "Подстрока email или ФИО без учёта регистра"],
        ],
        response="200 Page<UserRead> — пароли и хеши в ответ не попадают",
        errors=["401 invalid_token", "403 permission_denied"],
    )

    endpoint(
        document, "GET", "/policies", "admin, operator",
        "Список полисов с пагинацией, поиском и фильтрами. Поиск идёт по номеру, программе и "
        "ФИО пациента. Мягко удалённые полисы скрыты, пока не запрошен include_deleted.",
        params=[
            ["page", "integer", "нет", "Номер страницы, по умолчанию 1"],
            ["size", "integer", "нет", "Размер страницы 1–100, по умолчанию 20"],
            ["search", "string", "нет", "Номер, программа или ФИО пациента"],
            ["status", "string", "нет", "ACTIVE / EXPIRED / BLOCKED"],
            ["patient_id", "integer", "нет", "Только полисы указанного пациента"],
            ["include_deleted", "boolean", "нет", "Показать мягко удалённые"],
        ],
        response="200 Page<PolicyRead>",
        errors=["401 invalid_token", "403 permission_denied"],
    )

    endpoint(
        document, "POST", "/policies", "admin",
        "Создание полиса. Пациент должен существовать и иметь роль patient; номер уникален и "
        "нормализуется в верхний регистр; дата окончания не может быть раньше начала.",
        body=(
            '{\n  "number": "POL-2026-000123",\n  "patient_id": 5,\n'
            '  "program_name": "ДМС «Стандарт»",\n  "insurance_company": "MedInsurance",\n'
            '  "valid_from": "2026-01-01",\n  "valid_to": "2026-12-31",\n'
            '  "coverage_limit": "500000.00",\n  "status": "ACTIVE"\n}'
        ),
        response=(
            "201\n"
            '{"id": 3, "number": "POL-2026-000123", "patient_id": 5,\n'
            ' "patient": {"id": 5, "full_name": "Петров Пётр Петрович", …},\n'
            ' "coverage_limit": "500000.00", "used_amount": "0.00",\n'
            ' "remaining_limit": "500000.00", "status": "ACTIVE", …}'
        ),
        errors=["403 permission_denied", "404 not_found (пациент)", "409 policy_number_exists",
                "422 invalid_patient / ошибки полей"],
    )

    endpoint(
        document, "GET", "/policies/mine", "patient",
        "Полисы текущего пациента. Отдельный эндпоинт, потому что справочник целиком пациенту "
        "недоступен, а полис нужен форме заявки.",
        params=[
            ["page", "integer", "нет", "Номер страницы"],
            ["size", "integer", "нет", "Размер страницы 1–100, по умолчанию 100"],
            ["status", "string", "нет", "ACTIVE / EXPIRED / BLOCKED"],
        ],
        response="200 Page<PolicyRead> — только полисы текущего пользователя",
        errors=["401 invalid_token", "403 permission_denied (роль не patient)"],
    )

    endpoint(
        document, "GET", "/policies/{policy_id}", "admin, operator",
        "Полис по идентификатору. Мягко удалённый полис возвращает 404.",
        params=[["policy_id", "integer (path)", "да", "Идентификатор полиса"]],
        response="200 PolicyRead",
        errors=["401", "403", "404 not_found"],
    )

    endpoint(
        document, "PATCH", "/policies/{policy_id}", "admin",
        "Частичное обновление: меняются только переданные поля. Период проверяется по итоговым "
        "значениям, номер — на уникальность.",
        params=[["policy_id", "integer (path)", "да", "Идентификатор полиса"]],
        body='{"coverage_limit": "750000.00", "status": "BLOCKED"}',
        response="200 PolicyRead (остаток лимита пересчитан)",
        errors=["403", "404", "409 policy_number_exists", "422 invalid_policy_period / invalid_patient"],
    )

    endpoint(
        document, "DELETE", "/policies/{policy_id}", "admin",
        "Мягкое удаление: строка остаётся в БД, deleted_at заполняется, статус меняется на "
        "BLOCKED. Повторное удаление возвращает 404.",
        params=[["policy_id", "integer (path)", "да", "Идентификатор полиса"]],
        response="204 No Content (пустое тело)",
        errors=["403", "404"],
    )

    endpoint(
        document, "POST", "/claims", "patient",
        "Создание черновика заявки. Автор — текущий пользователь; полис, если указан, должен "
        "принадлежать ему. Номер генерируется автоматически, в историю пишется запись CREATED.",
        body=(
            '{\n  "policy_id": 1,\n  "service_description": "Консультация кардиолога, ЭКГ",\n'
            '  "diagnosis": "I10",\n  "requested_amount": "4500.00",\n'
            '  "comment": "Хроническая усталость"\n}'
        ),
        response=(
            "201\n"
            '{"id": 2, "number": "CLM-2026-000002", "status": "DRAFT", "author_id": 5,\n'
            ' "policy_id": 1, "author": {"id": 5, "full_name": "Петров Пётр Петрович"},\n'
            ' "policy": {"number": "POL-DEMO-0001", …},\n'
            ' "history": [{"action": "CREATED", "to_status": "DRAFT", …}]}'
        ),
        errors=["403 permission_denied (чужой полис)", "404 not_found (полис, организация)",
                "422 ошибки полей"],
    )

    endpoint(
        document, "GET", "/claims", "любая авторизованная роль",
        "Заявки текущего пользователя с пагинацией и фильтром по статусу. Очереди по ролям "
        "появятся в Спринте 2; сейчас сотрудник увидит только собственные заявки (их обычно нет) "
        "и открывает нужную по ссылке.",
        params=[
            ["page", "integer", "нет", "Номер страницы"],
            ["size", "integer", "нет", "Размер страницы 1–100, по умолчанию 20"],
            ["status", "string", "нет", "Фильтр по статусу заявки"],
        ],
        response="200 Page<ClaimRead>",
        errors=["401 invalid_token"],
    )

    endpoint(
        document, "GET", "/claims/{claim_id}", "автор или staff-роль",
        "Карточка заявки: данные, автор, полис и полная история изменений. Staff-роли "
        "(operator, doctor, financier, admin) видят любую заявку, пациент — только свою.",
        params=[["claim_id", "integer (path)", "да", "Идентификатор заявки"]],
        response="200 ClaimDetail",
        errors=["401", "403 permission_denied", "404 not_found"],
    )

    endpoint(
        document, "PATCH", "/claims/{claim_id}", "patient, только автор",
        "Правка черновика. Разрешена только автору и только в статусе DRAFT; после отправки "
        "возвращается 409 claim_locked. Каждое изменение фиксируется в истории (action=UPDATED).",
        params=[["claim_id", "integer (path)", "да", "Идентификатор заявки"]],
        body='{"diagnosis": "I11", "requested_amount": "5200.00"}',
        response="200 ClaimDetail — поля обновлены, история дополнена",
        errors=["403 permission_denied", "404 not_found", "409 claim_locked", "422"],
    )

    # ------------------------------------------------------------------ 10
    heading(document, "10. Аутентификация и авторизация", 1)
    heading(document, "10.1. JWT", 2)
    para(
        document,
        "Токен подписывается HS256 секретом из настроек. В полезной нагрузке: sub "
        "(идентификатор пользователя строкой), role (для клиента), iat, exp и type=access. "
        "Срок жизни — 60 минут, продление не предусмотрено: истёкший токен даёт 401, SPA "
        "сбрасывает сессию и предлагает войти снова.",
    )
    code(
        document,
        '{"sub": "5", "role": "patient", "iat": 1792250000,\n'
        ' "exp": 1792253600, "type": "access"}',
    )
    para(
        document,
        "При разборе токена проверяются подпись, срок и тип. Ошибки не раскрывают причину: "
        "клиент всегда получает 401 с кодом invalid_token и заголовком WWW-Authenticate: Bearer.",
    )
    heading(document, "10.2. Зависимости доступа", 2)
    code(
        document,
        "oauth2_scheme = OAuth2PasswordBearer(tokenUrl=\"/auth/login\", auto_error=False)\n\n"
        "@router.get(\"/claims\", dependencies=[Depends(require_role(RoleCode.ADMIN))])\n"
        "def list_claims(...): ...\n\n"
        "def require_role(*roles: RoleCode) -> Callable[..., User]:\n"
        "    allowed = frozenset(roles)\n"
        "    def dependency(current_user: User = Depends(get_current_user)) -> User:\n"
        "        if current_user.role not in allowed:\n"
        "            raise PermissionDeniedError(...)\n"
        "        return current_user\n"
        "    return dependency",
    )
    table(
        document,
        ["Операция", "patient", "operator", "doctor", "financier", "admin"],
        [
            ["GET /auth/me", "✔", "✔", "✔", "✔", "✔"],
            ["GET /auth/users", "—", "—", "—", "—", "✔"],
            ["GET /policies, /policies/{id}", "—", "✔", "—", "—", "✔"],
            ["GET /policies/mine", "✔", "—", "—", "—", "—"],
            ["POST/PATCH/DELETE /policies", "—", "—", "—", "—", "✔"],
            ["POST /claims", "✔", "—", "—", "—", "—"],
            ["GET /claims, /claims/{id}", "свои", "все", "все", "все", "все"],
            ["PATCH /claims/{id}", "свой DRAFT", "—", "—", "—", "—"],
        ],
        [5.4, 2.2, 2.2, 2.2, 2.4, 2.2],
        font_size=9.0,
        center_columns=(1, 2, 3, 4, 5),
    )
    para(
        document,
        "Роль хранится в users.role и читается из БД на каждом запросе — изменение роли "
        "действует сразу, даже со старым токеном. В токене роль дублируется только для "
        "удобства клиента и не используется для проверки доступа.",
    )

    # ------------------------------------------------------------------ 11
    heading(document, "11. Обработка ошибок и валидация", 1)
    para(
        document,
        "Доменные ошибки наследуются от AppError и несут HTTP-статус и стабильный код. "
        "Единый обработчик превращает их в JSON, поэтому клиент не разбирает текст сообщений. "
        "Ошибки схем Pydantic обрабатывает FastAPI (422).",
    )
    table(
        document,
        ["Исключение", "HTTP", "code", "Когда"],
        [
            ["EmailAlreadyExistsError", "409", "email_already_exists", "Регистрация занятого email"],
            ["InvalidCredentialsError", "401", "invalid_credentials", "Неверная пара email/пароль"],
            ["InvalidTokenError", "401", "invalid_token", "Токен отсутствует, битый или истёк"],
            ["PermissionDeniedError", "403", "permission_denied", "Роль, владелец или активность"],
            ["RoleSelectionForbiddenError", "403", "role_selection_forbidden", "Служебная роль при регистрации"],
            ["NotFoundError", "404", "not_found", "Объект не найден или удалён"],
            ["PolicyNumberExistsError", "409", "policy_number_exists", "Дубликат номера полиса"],
            ["ClaimLockedError", "409", "claim_locked", "Правка не-черновика"],
            ["InvalidPatientError", "422", "invalid_patient", "Полис не на пациента"],
            ["InvalidPolicyPeriodError", "422", "invalid_policy_period", "Некорректный период"],
        ],
        [5.4, 1.6, 5.0, 5.0],
        font_size=8.8,
        center_columns=(1,),
    )
    para(
        document,
        "Ответ на 422 от Pydantic сохраняет стандартную структуру FastAPI: detail — список "
        "объектов с loc (путь к полю) и msg. SPA отображает эти сообщения пользователю.",
    )

    # ------------------------------------------------------------------ 12
    heading(document, "12. Сервисный слой: бизнес-правила", 1)
    table(
        document,
        ["Функция", "Правила и побочные эффекты"],
        [
            ["auth_service.register_user", "Нормализация email и ФИО, проверка политики пароля "
                                           "(схема), bcrypt, обработка гонки через IntegrityError → 409"],
            ["auth_service.authenticate_user", "Поиск без учёта регистра, проверка хеша, отказ "
                                              "отключённой учётной записи (403)"],
            ["auth_service.list_users", "Фильтр по роли, поиск по email/ФИО, пагинация"],
            ["policy_service.list_policies", "Фильтры, поиск (в т.ч. по ФИО через exists), "
                                             "исключение мягко удалённых, сортировка по id DESC"],
            ["policy_service.create_policy", "Проверка пациента и роли patient, уникальность "
                                             "номера, commit + rollback при IntegrityError"],
            ["policy_service.update_policy", "Частичное обновление, проверка периода по итоговым "
                                             "значениям до мутации, проверка нового пациента"],
            ["policy_service.soft_delete_policy", "deleted_at = now, status = BLOCKED"],
            ["claim_service.create_draft", "Полис принадлежит автору, МО существует, временный "
                                           "номер → flush → CLM-ГГГГ-NNNNNN, запись CREATED"],
            ["claim_service.update_draft", "Только автор и DRAFT, повторная проверка полиса, "
                                           "запись UPDATED, пустой запрос не пишет историю"],
            ["claim_service.get_claim_for_user", "Проверка автора или staff-роли (403), иначе 404"],
            ["claim_service.build_claim_number", "CLM-{год}-{id:06d}; год из created_at"],
        ],
        [5.0, 12.0],
        font_size=8.8,
    )
    para(
        document,
        "Сервисы сами управляют транзакцией: успешный путь завершается commit, нарушение "
        "уникальности — rollback и доменная ошибка. Роутеры не вызывают commit, чтобы правило "
        "не могло быть частично применено.",
    )

    # ------------------------------------------------------------------ 13
    heading(document, "13. Тестирование и покрытие", 1)
    para(
        document,
        "Тесты изолированы: на каждую проверку создаётся отдельная база SQLite со всей схемой, "
        "зависимость get_db подменяется сессией на эту базу, JWT выпускаются реальной функцией. "
        "В тестовой SQLite регистрируется Unicode-версия lower(), иначе поиск по кириллице вёл "
        "бы себя иначе, чем в PostgreSQL.",
    )
    table(
        document,
        ["Файл", "Тестов", "Что проверяет"],
        [
            ["test_auth.py", "28", "Регистрация, политика пароля, дубликаты, вход, JWT "
                                   "(в т.ч. просроченный и битый), профиль, отключённый аккаунт"],
            ["test_claims.py", "29", "Черновики, номер, автор, чужой полис, правка, блокировка, "
                                     "история, видимость для staff"],
            ["test_policies.py", "19", "CRUD, пагинация, поиск, фильтры, период, дубликат, "
                                       "мягкое удаление"],
            ["test_rbac.py", "19", "Матрица доступа по пяти ролям, require_role, анонимный доступ"],
            ["test_services.py", "19", "Границы действия полиса, остаток лимита, формат номера, "
                                       "матрица видимости"],
            ["test_health.py", "8", "Health, OpenAPI, схема Bearer, теги, Swagger UI"],
            ["test_directory.py", "7", "Свои полисы пациента, справочник пользователей admin"],
            ["test_constraints.py", "4", "CHECK статусов и периода, UNIQUE номера на уровне БД"],
            ["test_config.py", "4", "Разбор CORS_ORIGINS/DATABASE_URL — регрессия запуска в Docker"],
            ["Итого", "137", "Все проходят"],
        ],
        [4.2, 1.8, 11.0],
        font_size=8.8,
        center_columns=(1,),
    )
    table(
        document,
        ["Модуль", "Инструкций", "Покрытие"],
        [
            ["api/routers (health, auth, policies, claims)", "97", "100 %"],
            ["api/deps.py", "37", "92 %"],
            ["core (config, exceptions, security)", "117", "97–100 %"],
            ["db (base, session)", "45", "62–100 %"],
            ["models (enums, user, policy, claim, payment)", "203", "100 %"],
            ["schemas (common, user, policy, claim)", "179", "92–100 %"],
            ["services (auth, policies, claims)", "209", "92–100 %"],
            ["Итого по backend", "913", "97 % (24 непокрытых)"],
        ],
        [8.6, 3.0, 5.4],
        font_size=9.0,
        center_columns=(1, 2),
    )
    para(
        document,
        "Не покрыты в основном ветки обработки редких ошибок драйвера и создание движка в "
        "db/session.py. Команды: pytest -q; pytest --cov=app --cov-report=term.",
        size=10,
        italic=True,
    )

    # ------------------------------------------------------------------ 14
    heading(document, "14. Безопасность", 1)
    bullets(
        document,
        [
            "Пароли хранятся только как bcrypt-хеши с солью; длина ограничена 72 байтами "
            "(ограничение bcrypt), что проверяется валидатором схемы.",
            "JWT подписывается секретом из окружения; секрет по умолчанию предназначен только "
            "для локального запуска и должен быть заменён.",
            "Единый ответ 401 не раскрывает, существует ли пользователь или истёк токен.",
            "Доступ к объектам проверяется по владельцу: пациент не увидит чужой полис или "
            "заявку, попытка даёт 403, отсутствующий объект — 404.",
            "Проверка роли выполняется по данным БД на каждом запросе, а не по claim токена.",
            "Валидация Pydantic ограничивает длины, числовые диапазоны и форматы до обращения к БД.",
            "SQL-инъекции исключены: запросы строятся через SQLAlchemy с параметрами.",
            "Секреты и .env исключены из репозитория; CORS ограничен списком origin.",
        ],
    )
    callout(
        document,
        "Что ещё не сделано (осознанно)",
        "Нет refresh-токенов, списка отозванных токенов, ограничения частоты попыток входа и "
        "двухфакторной аутентификации. Для учебного MVP это допустимо и зафиксировано в "
        "техническом долге; при выходе за пределы учебного проекта — обязательные задачи.",
        fill="FFF4E5",
    )

    # ------------------------------------------------------------------ 15
    heading(document, "15. Производительность и масштабирование", 1)
    bullets(
        document,
        [
            "Все списки пагинированы (page/size, лимит 100), поэтому ответ не растёт с объёмом данных.",
            "Индексы созданы на email, номер полиса, номер заявки, внешние ключи и статусы — "
            "это основные фильтры и соединения.",
            "Связи для карточки заявки подгружаются через selectinload, что исключает N+1 при "
            "сериализации вложенных объектов.",
            "Стек синхронный: для MVP это проще и предсказуемее; при росте нагрузки узкие места "
            "переводятся на async SQLAlchemy или выносятся в отдельные сервисы.",
            "Файлы (Спринт 2) будут храниться локально за абстракцией хранилища — переход на "
            "S3/MinIO не потребует изменения API.",
            "Тяжёлые операции (экспорт реестров, отчёты) планируется выполнять через "
            "BackgroundTasks — уже предусмотрено requirement-ами Спринта 3.",
        ],
    )

    # ------------------------------------------------------------------ 16
    heading(document, "16. Качество кода и соглашения", 1)
    table(
        document,
        ["Правило", "Как соблюдается"],
        [
            ["PEP 8", "Единый стиль, длина строк, пустые строки между блоками"],
            ["Type hints", "Аннотации у всех функций, включая зависимости и сервисы"],
            ["Google docstrings", "Args/Returns/Raises у публичных функций и классов"],
            ["Кастомные исключения", "AppError и наследники вместо raise Exception"],
            ["Комментарии «почему»", "Пояснения неочевидных решений (NoDecode, временный номер, "
                                     "batch mode, Unicode lower)"],
            ["Атомарность", "Изменения группируются по функциональным блокам (MASTER.md)"],
            ["Тесты", "На каждую новую функцию — проверки happy path, границ и ошибок"],
        ],
        [5.0, 12.0],
        font_size=9.0,
    )
    para(
        document,
        "Линтер в пайплайн пока не подключён: рекомендуется добавить ruff с конфигурацией "
        "line-length = 100 и набором правил E,F,I,UP,B, а также mypy в нестрогом режиме.",
        size=10,
        italic=True,
    )

    # ------------------------------------------------------------------ 17
    heading(document, "17. Технический долг и план развития", 1)
    table(
        document,
        ["Область", "Долг", "План"],
        [
            ["Аутентификация", "Нет refresh-токена и rate limiting", "Спринт 2: refresh + лимит "
                                                                      "попыток входа"],
            ["Код", "PolicyNotAvailableError и DuplicateEntityError объявлены, но не используются",
             "Удалить или задействовать при проверке полиса в Спринте 2"],
            ["Инструменты", "Нет ruff/mypy/CI", "Добавить линтер и GitHub Actions"],
            ["Тесты", "Нет нагрузочных и контрактных тестов", "Контрактные тесты OpenAPI в Спринте 2"],
            ["Данные", "used_amount не обновляется", "Пересчёт при оплате (Спринт 3)"],
            ["Файлы", "Таблица есть, API нет", "Загрузка/скачивание в Спринте 2"],
            ["Наблюдаемость", "Только логи Uvicorn", "Структурные логи и метрики при выходе за MVP"],
        ],
        [3.6, 7.0, 6.4],
        font_size=8.8,
    )

    page_break(document)

    # ------------------------------------------------------------- appendices
    heading(document, "Приложение A. Перечень файлов backend", 1)
    table(
        document,
        ["Файл / каталог", "Назначение"],
        [
            ["app/main.py", "Фабрика приложения, CORS, OpenAPI, health-роутер, обработчики"],
            ["app/core/config.py", "Settings, NoDecode для CORS_ORIGINS, кеш настроек"],
            ["app/core/security.py", "bcrypt-хеширование, создание и разбор JWT"],
            ["app/core/exceptions.py", "AppError, доменные исключения, единый обработчик"],
            ["app/db/base.py", "Declarative Base, TimestampMixin, enum_type, enum_check"],
            ["app/db/session.py", "engine, SessionLocal, зависимость get_db"],
            ["app/models/enums.py", "RoleCode, ClaimStatus, PolicyStatus, PaymentType, …"],
            ["app/models/user.py", "User, Role, MedicalOrganization"],
            ["app/models/policy.py", "Policy, remaining_limit, is_valid_on"],
            ["app/models/claim.py", "Claim, ClaimStatusHistory, ClaimFile"],
            ["app/models/payment.py", "Payment, PaymentRegistry"],
            ["app/schemas/common.py", "Page[T], MessageResponse"],
            ["app/schemas/user.py", "UserCreate/Read/Short, TokenResponse, политика пароля"],
            ["app/schemas/policy.py", "PolicyCreate/Update/Read, проверка периода и номера"],
            ["app/schemas/claim.py", "ClaimCreate/Update/Read/Detail, ClaimHistoryRead"],
            ["app/services/auth_service.py", "Регистрация, аутентификация, каталог пользователей"],
            ["app/services/policy_service.py", "CRUD полисов, поиск, soft delete"],
            ["app/services/claim_service.py", "Черновики, нумерация, история, правила доступа"],
            ["app/api/deps.py", "get_current_user, require_role"],
            ["app/api/routers/health.py", "GET /health"],
            ["app/api/routers/auth.py", "Регистрация, логин, профиль, справочник"],
            ["app/api/routers/policies.py", "Справочник полисов и /policies/mine"],
            ["app/api/routers/claims.py", "Черновики и карточка заявки"],
            ["alembic/env.py", "Подключение метаданных, URL из настроек, batch для SQLite"],
            ["alembic/versions/0001_initial_schema.py", "9 таблиц, CHECK/UNIQUE/индексы, сид ролей"],
            ["scripts/seed_demo.py", "Демо-данные, идемпотентность, --reset"],
            ["tests/conftest.py", "SQLite на тест, подмена get_db, фабрики, Unicode lower"],
            ["tests/test_*.py", "9 файлов, 137 проверок"],
            ["requirements.txt / requirements-dev.txt", "Зависимости runtime и разработки"],
            ["pytest.ini", "pythonpath, отключение кеша, строгие маркеры"],
            ["Dockerfile / docker-entrypoint.sh", "Образ, ожидание БД, миграции, запуск"],
            [".dockerignore / .env.example", "Контекст сборки и шаблон конфигурации"],
        ],
        [6.4, 10.6],
        font_size=8.6,
    )

    heading(document, "Приложение B. Переменные окружения", 1)
    table(
        document,
        ["Переменная", "Пример", "Обязательна"],
        [
            ["DATABASE_URL", "postgresql+psycopg://dms:dms@db:5432/dms", "да (есть dev-значение)"],
            ["JWT_SECRET_KEY", "длинная случайная строка", "да в эксплуатации"],
            ["JWT_ALGORITHM", "HS256", "нет"],
            ["ACCESS_TOKEN_EXPIRE_MINUTES", "60", "нет"],
            ["CORS_ORIGINS", "http://localhost:8080,http://localhost:5173", "нет"],
            ["ALLOW_PUBLIC_ROLE_SELECTION", "false", "нет"],
            ["SQL_ECHO", "false", "нет"],
            ["ENVIRONMENT", "local | docker | test", "нет"],
            ["APP_NAME / APP_VERSION", "MedInsurance API / 0.1.0", "нет"],
        ],
        [6.0, 8.4, 2.6],
        font_size=9.0,
    )

    heading(document, "Приложение C. Сводка кодов ошибок", 1)
    table(
        document,
        ["HTTP", "code", "Что делать клиенту"],
        [
            ["401", "invalid_credentials", "Показать «неверный email или пароль», не различать причины"],
            ["401", "invalid_token", "Сбросить токен, предложить повторный вход"],
            ["403", "permission_denied", "Скрыть действие; показать, что доступ ограничен ролью"],
            ["403", "role_selection_forbidden", "Не предлагать выбор служебной роли"],
            ["404", "not_found", "Показать «не найдено», обновить список"],
            ["409", "email_already_exists", "Подсказать войти или восстановить доступ"],
            ["409", "policy_number_exists", "Показать, что номер занят"],
            ["409", "claim_locked", "Заблокировать форму, показать статус заявки"],
            ["422", "invalid_patient / invalid_policy_period", "Подсветить поле формы"],
            ["422", "Pydantic validation_error", "Разобрать detail[].loc и показать у поля"],
        ],
        [1.6, 6.4, 9.0],
        font_size=8.8,
        center_columns=(0,),
    )

    heading(document, "Приложение D. Диагностика типовых проблем", 1)
    table(
        document,
        ["Симптом", "Причина", "Решение"],
        [
            ["SettingsError: error parsing value for field \"cors_origins\"",
             "Список задан строкой без NoDecode", "Оставить NoDecode или передать JSON-массив"],
            ["StringDataRightTruncation: не умещается в varchar(32)",
             "Слишком длинный номер (например, TMP- + 32 hex)", "Держать временный номер ≤ 32 символов"],
            ["Поиск по-русски не находит записи в тестах",
             "SQLite lower() не работает с кириллицей", "Регистрировать Unicode-lower в conftest"],
            ["alembic check показывает новые операции",
             "Модели изменены без миграции", "Сгенерировать и проверить миграцию"],
            ["Connection refused при старте",
             "PostgreSQL ещё не готов", "Дождаться healthcheck (entrypoint делает это сам)"],
            ["401 сразу после входа",
             "Истёк срок токена или в .env другой секрет", "Проверить exp и JWT_SECRET_KEY"],
            ["403 на /policies под пациентом",
             "Ожидаемое поведение RBAC", "Использовать /policies/mine"],
            ["Контейнер backend перезапускается",
             "Ошибка конфигурации или миграции", "docker compose logs backend"],
        ],
        [5.6, 5.4, 6.0],
        font_size=8.6,
    )

    heading(document, "Приложение E. Чек-лист code review", 1)
    bullets(
        document,
        [
            "Маршрут объявляет доступ через require_role и не содержит бизнес-логики.",
            "Новая функция сервиса имеет type hints, Google docstring и доменные исключения.",
            "Все входные данные описаны схемой Pydantic с ограничениями длины и диапазона.",
            "Изменение схемы БД сопровождается миграцией, обратимой и проверенной на PostgreSQL.",
            "Новая проверка покрыта тестами: успех, границы, ошибка.",
            "Изменения API отражены в Swagger и в Postman-коллекции.",
            "Обновлены CHANGELOG.md и карта репозитория в MASTER.md.",
            "Секреты не попали в код и в .env.example; CORS не расширен без необходимости.",
            "Запросы к БД не создают N+1 (для вложенных объектов — selectinload).",
            "Транзакция завершается commit только в сервисе, при ошибке — rollback.",
        ],
    )

    output = DOCS_DIR / FILE_NAME
    document.save(output)
    return output


def main() -> None:
    """Точка входа."""
    path = build()
    print(f"OK {path.name} ({path.stat().st_size / 1024:.1f} КБ)")


if __name__ == "__main__":
    main()
