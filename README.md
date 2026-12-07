# MedInsurance — система обработки страховых случаев ДМС

Веб-система страховой компании, работающей по программам **добровольного медицинского
страхования**. Система ведёт полисы и застрахованных лиц, принимает заявки на медицинские
услуги, проверяет полис, проводит медицинскую экспертизу, согласует сумму и формирует реестры
оплаты медицинским организациям.

> ДМС — это не страхование жизни. Система оплачивает медицинские услуги, оказанные
> застрахованным лицам в клиниках; рисковых выплат здесь нет.

**Текущая версия: v1.0 — сквозной процесс обработки заявки.**

## Сквозной процесс

1. Пациент создаёт черновик заявки, указывает полис, клинику, услугу и прикладывает документы.
2. Пациент отправляет заявку — она попадает в очередь оператора.
3. Оператор проверяет полис и подтверждает лимит покрытия либо отклоняет заявку.
4. Врач-эксперт берёт заявку в работу и выносит медицинское заключение.
5. Финансист рассчитывает сумму, выбирает тип оплаты (авансовая или фактовая) и согласует её.
6. Одобренные к оплате заявки попадают в реестр клиники; реестр отправляется и оплачивается,
   выгружается в Excel.
7. На каждом переходе участники получают внутренние уведомления, а в карточке ведётся audit log.

```
DRAFT → SUBMITTED → POLICY_CHECK_OK → MEDICAL_REVIEW → APPROVED
      → FINANCE_REVIEW → FINANCE_APPROVED → PAID
REJECTED — терминальное состояние после проверки полиса, экспертизы или финансов
```

## Реализованные возможности

### Заявки

- создание и редактирование черновика, отправка на рассмотрение;
- проверка полиса оператором с обязательной причиной отклонения;
- очередь врача-эксперта, медицинское заключение с согласованной суммой;
- финансовый анализ, проверка остатка лимита полиса, тип оплаты;
- загрузка документов (PDF/JPG/PNG до 10 МБ), скачивание и удаление;
- история статусов, комментарии и полный audit log;
- очереди ролей `operator`, `doctor`, `finance`, поиск и фильтры.

### Финансы и отчётность

- платежи со статусами `PLANNED / SENT / PAID / CANCELED`;
- реестры оплаты медицинским организациям `DRAFT → SENT → PAID`;
- экспорт реестра в Excel без внешних зависимостей;
- дашборд: KPI, распределение по статусам и программам ДМС, последние заявки;
- справочники медицинских организаций, полисов и пользователей;
- внутренние уведомления с непрочитанным счётчиком.

### Роли

| Раздел | patient | operator | doctor | financier | admin |
|---|---|---|---|---|---|
| Свои заявки и документы | ✔ | ✔ | ✔ | ✔ | ✔ |
| Очередь проверки полиса | — | ✔ | — | — | ✔ |
| Медицинская экспертиза | — | — | ✔ | — | ✔ |
| Финансовое согласование | — | — | — | ✔ | ✔ |
| Реестры и экспорт Excel | — | — | — | ✔ | ✔ |
| Справочник полисов | свои | чтение | — | — | ✔ |
| Медицинские организации | — | — | — | — | ✔ |
| Пользователи | — | — | — | — | ✔ |
| Аналитика | — | ✔ | ✔ | ✔ | ✔ |

## Стек

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16, Pydantic v2, PyJWT,
  Passlib/bcrypt, Uvicorn.
- **Frontend:** React 18, TypeScript, Vite 6, React Router 6, axios, собственный UI-kit на CSS.
- **Инфраструктура:** Docker Compose (PostgreSQL + backend + nginx/SPA), pytest, Vitest.
- **Тесты:** SQLite с переносимой схемой; миграции совместимы с PostgreSQL и SQLite.

## Структура репозитория

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI, OpenAPI, CORS, обработчики ошибок
│   │   ├── core/                  # config, security (bcrypt+JWT), exceptions
│   │   ├── db/                    # Base, session, enum helpers
│   │   ├── models/                # users, policies, claims, files, notifications, payments
│   │   ├── schemas/               # Pydantic v2: claims, registries, reports, organizations
│   │   ├── services/              # бизнес-логика: заявки, файлы, финансы, реестры, отчёты
│   │   └── api/                   # deps (require_role), routers
│   ├── alembic/versions/          # 0001 initial, 0002 workflow + notifications
│   ├── scripts/seed_demo.py       # операционные данные: заявки во всех статусах, реестры
│   ├── tests/                     # pytest: happy path, границы, ошибки, RBAC
│   ├── Dockerfile, docker-entrypoint.sh, requirements*.txt, pytest.ini
├── frontend/
│   ├── src/api/                   # axios-клиент и ресурсы API
│   ├── src/auth/                  # контекст, защита роутов, роли и форматтеры
│   ├── src/layout/AppLayout.tsx    # sidebar, header, уведомления
│   ├── src/pages/                 # рабочий стол, заявки, карточка, реестры, аналитика, админка
│   ├── src/shared/                # UI-kit: иконки, бейджи, модалки, KPI-карточки
│   ├── src/styles/global.css      # дизайн-токены, компоненты, адаптив
│   ├── Dockerfile, nginx.conf
├── docker-compose.yml
├── MedInsurance.postman_collection.json
├── CHANGELOG.md, MASTER.md, TECHDEBT.md
└── .env.example
```

## Быстрый старт: Docker Compose

```bash
cp .env.example .env          # при необходимости поменяйте JWT_SECRET_KEY
docker compose up --build -d
docker compose exec backend python -m scripts.seed_demo
```

| Сервис | URL |
|---|---|
| SPA | http://localhost:8080 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| PostgreSQL | `localhost:5433` (логин/пароль `dms`/`dms`, БД `dms`) |

Backend применяет миграции при старте (`docker-entrypoint.sh` ждёт PostgreSQL и выполняет
`alembic upgrade head`), затем запускает Uvicorn. Nginx раздаёт SPA и проксирует API на backend.

## Локальный запуск без Docker

### 1. База данных

```bash
createdb -U postgres dms          # или CREATE DATABASE dms;
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # Linux/macOS: cp .env.example .env
alembic upgrade head
python -m scripts.seed_demo
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
pnpm install
pnpm dev                         # http://localhost:5173
```

Проект использует `node-linker=hoisted` (см. `pnpm-workspace.yaml`): плоская раскладка
`node_modules` избавляет от проблем с junction-ссылками на Windows. Требуется Node.js 20+ и
pnpm 10+.

## Миграции

```bash
cd backend
alembic upgrade head             # применить
alembic downgrade base           # откатить всё
alembic current                  # текущая ревизия
alembic check                    # модели и схема не разошлись
```

ENUM хранится как `VARCHAR` + `CHECK`, поэтому одна и та же ревизия применяется к PostgreSQL и
к SQLite (тесты).

## Учётные записи для локальной работы

`python -m scripts.seed_demo` создаёт по одному пользователю на роль, две клиники, полисы,
девять заявок во всех статусах и два реестра. Пароль для всех — `Passw0rd!`.

| Email | Роль |
|---|---|
| `patient@medinsurance.ru` | пациент |
| `operator@medinsurance.ru` | оператор |
| `doctor@medinsurance.ru` | врач-эксперт |
| `financier@medinsurance.ru` | финансист |
| `admin@medinsurance.ru` | администратор |

Скрипт идемпотентен (повторный запуск не создаёт дублей), поддерживает `--reset`.

## API

Полная спецификация — в Swagger (`/docs`) и `openapi.json`. Все защищённые роуты требуют
`Authorization: Bearer <token>`; Swagger авторизуется через кнопку **Authorize**
(`username` = email).

| Метод | Путь | Роли | Назначение |
|---|---|---|---|
| GET | `/health` | — | Проверка доступности |
| POST | `/auth/register` | — | Регистрация пациента |
| POST | `/auth/login` | — | Получение JWT (form-urlencoded) |
| GET | `/auth/me` | любая | Текущий профиль |
| GET | `/auth/users` | admin | Справочник пользователей |
| POST | `/auth/users` | admin | Создание пользователя любой роли |
| PATCH | `/auth/users/{id}/active` | admin | Включить/отключить доступ |
| GET | `/policies` | admin, operator | Полисы: пагинация, поиск, фильтры |
| POST | `/policies` | admin | Создание полиса |
| GET/PATCH/DELETE | `/policies/{id}` | admin (чтение — operator) | Карточка, правка, soft delete |
| GET | `/policies/mine` | patient | Свои полисы |
| GET | `/organizations` | staff | Справочник клиник |
| POST/PUT | `/organizations[/{id}]` | admin | Создание и правка клиники |
| POST | `/claims` | patient | Создать черновик |
| GET | `/claims` | любая | Свои заявки или реестр для staff |
| GET | `/claims/queue?scope=` | staff | Очередь operator/doctor/finance |
| GET | `/claims/{id}` | автор, staff | Карточка с документами и историей |
| PATCH | `/claims/{id}` | автор | Правка черновика |
| POST | `/claims/{id}/submit` | автор | Отправка заявки |
| POST | `/claims/{id}/policy-check` | operator, admin | Проверка полиса |
| POST | `/claims/{id}/medical-review` | doctor, admin | Взять в экспертизу |
| POST | `/claims/{id}/medical-decision` | doctor, admin | Медицинское заключение |
| POST | `/claims/{id}/finance-start` | financier, admin | Принять в финансовый анализ |
| POST | `/claims/{id}/finance-decision` | financier, admin | Согласовать сумму и тип оплаты |
| POST | `/claims/{id}/comments` | автор, staff | Комментарий в историю |
| POST | `/claims/{id}/files` | автор, staff | Загрузить документ |
| GET | `/claims/{id}/files/{fileId}/download` | автор, staff | Скачать документ |
| DELETE | `/claims/{id}/files/{fileId}` | автор, admin | Удалить документ |
| GET | `/notifications` | любая | Свои уведомления |
| GET | `/notifications/summary` | любая | Непрочитанные |
| POST | `/notifications/{id}/read` | любая | Отметить прочитанным |
| POST | `/notifications/read-all` | любая | Прочитать все |
| GET | `/registries` | financier, admin | Список реестров |
| POST | `/registries` | financier, admin | Сформировать реестр |
| GET | `/registries/{id}` | financier, admin | Реестр с составом |
| POST | `/registries/{id}/status?target=` | financier, admin | `SENT` / `PAID` |
| GET | `/registries/{id}/export` | financier, admin | Экспорт XLSX |
| GET | `/reports/summary` | staff | KPI и аналитика |

**Ошибки** единообразны: `{"detail": "...", "code": "snake_case_code", "details": {...}}`.
401 — нет/просрочен токен, 403 — недостаточно прав, 404 — объект не найден, 409 — конфликт
(дубль, недопустимый переход статуса, превышение лимита), 413 — файл слишком большой,
422 — ошибка валидации.

### Регистрация и роли

Самостоятельно регистрируется только роль `patient`. Учётные записи оператора, врача-эксперта,
финансиста и администратора создаёт администратор или seed-скрипт. Флаг
`ALLOW_PUBLIC_ROLE_SELECTION=true` разрешает выбор роли при регистрации.

## Тесты

```bash
cd backend && pytest -q            # backend
cd frontend && pnpm test           # frontend (Vitest + Testing Library)
```

Backend: happy path полного процесса, граничные значения и ошибочные данные: регистрация и
токены, RBAC по каждой роли, CRUD полисов, заявки и переходы статусов, загрузка документов,
уведомления, реестры и экспорт, отчёты, ограничения БД, OpenAPI.

Frontend: разбор ошибок API, guard `ProtectedRoute`, валидация формы заявки.

## Линтеры и форматирование

```bash
cd frontend
pnpm lint          # ESLint 9 (flat config) для TS/React
pnpm format        # Prettier
pnpm format:check  # проверка стиля
pnpm typecheck     # tsc --noEmit
pnpm build         # production-сборка
```

## CI

`.github/workflows/ci.yml` запускается на push в `main`/`develop` и на pull request:

- **frontend** — `pnpm install --frozen-lockfile`, `pnpm typecheck`, `pnpm lint`, `pnpm build`,
  `pnpm test`;
- **backend** — `pip install -r requirements-dev.txt`, `pytest -q`.

## Postman

`MedInsurance.postman_collection.json` (schema v2.1) содержит 52 запроса в папках
`Service`, `Auth`, `Policies`, `Organizations`, `Claims`, `Notifications`, `Registries`,
`Reports`.

1. Импортируйте коллекцию.
2. Выполните `Auth → Login (admin)` — тестовый скрипт сохранит `access_token`.
3. `Policies → Create policy` сохранит `policyId`; `Claims → Create draft` — `claimId`;
   `Registries → Create registry` — `registryId`.
4. Запуск из CLI: `newman run MedInsurance.postman_collection.json`.

## Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://dms:dms@localhost:5432/dms` | Подключение SQLAlchemy |
| `JWT_SECRET_KEY` | dev-значение | Подпись JWT (обязательно менять в бою) |
| `JWT_ALGORITHM` | `HS256` | Алгоритм подписи |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Время жизни токена |
| `CORS_ORIGINS` | `localhost:5173`, `localhost:8080` | Разрешённые origin SPA |
| `UPLOAD_DIR` | `uploads` | Каталог документов заявок |
| `MAX_UPLOAD_SIZE_MB` | `10` | Максимальный размер файла |
| `ALLOW_PUBLIC_ROLE_SELECTION` | `false` | Разрешить выбор роли при регистрации |
| `SQL_ECHO` | `false` | Логирование SQL |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Базовый URL API для SPA |

## Ограничения

- документы хранятся в локальном каталоге, без внешнего объектного хранилища;
- access-токен без refresh-механизма (время жизни 1 час);
- уведомления доставляются опросом раз в 30 секунд, без WebSocket;
- пагинация и поиск на уровне SQL, без полнотекстового индекса;
- экспорт в Excel реализован стандартной библиотекой (минимальный XLSX без формул и диаграмм).

## Правила разработки

Репозиторий следует [MASTER.md](MASTER.md): обновление карты репозитория и `CHANGELOG.md`,
атомарные изменения, PEP 8 + type hints + Google docstrings, кастомные исключения, unit-тесты
на новую функциональность, актуальная Postman-коллекция для изменений API.
