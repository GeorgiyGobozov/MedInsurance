"""Генерация подробной документации frontend-части MedInsurance (docx).

Документ описывает архитектуру SPA, интеграцию с API, RBAC в интерфейсе, экраны, UI-kit,
сборку и эксплуатацию.

Запуск::

    python docs/generate_frontend_doc.py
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

DOC_CODE = "MED-INS-S1-FE-1.0"
FILE_NAME = f"Документация_Frontend_{REPORT_DATE.replace('.', '-')}.docx"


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
         space_after=4)
    para(document, "Frontend-приложение MedInsurance", size=20, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    para(
        document,
        "Архитектура SPA, интеграция с API, экраны, RBAC и UI-kit",
        size=11.5,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color=MUTED,
        space_after=22,
    )

    meta_rows = [
        ["Документ", DOC_CODE],
        ["Компонент", "SPA на React 18 + TypeScript (Vite)"],
        ["Версия продукта", "0.1.0 (инкремент v0.1, Спринт 1)"],
        ["Дата", REPORT_DATE],
        ["Версия документа", "1.0"],
        ["Статус", "Актуально для инкремента v0.1"],
    ]
    table(document, ["Параметр", "Значение"], meta_rows, [4.5, 12.5], font_size=10)

    team_rows = [
        ["Frontend", "Александр"],
        ["Дизайн и UI-kit", "Владимир"],
        ["Тимлид, Product Owner", "Георгий"],
        ["Группа / руководитель", f"{GROUP} · {SUPERVISOR}"],
    ]
    table(document, ["Роль", "Состав"], team_rows, [4.5, 12.5], font_size=10)

    para(document, "", space_after=26)
    para(document, f"Липецк, {REPORT_YEAR}", size=11, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=4)
    para(document, f"Команда: {TEAM}", size=9, align=WD_ALIGN_PARAGRAPH.CENTER, color=MUTED)


def build() -> Path:
    """Собрать документ и вернуть путь к нему."""
    document = setup_document(
        "Документация frontend-приложения MedInsurance (v0.1)",
        "Архитектура SPA, интеграция с API, экраны и UI-kit",
    )
    _running_header(document.sections[0], f"MedInsurance · Frontend · {DOC_CODE} · {REPORT_DATE}")
    _page_number_footer(document.sections[0], "— ")

    title_page(document)
    page_break(document)

    heading(document, "Содержание", 1)
    for item in (
        "1. Назначение документа и область действия",
        "2. Пользователи и сценарии",
        "3. Технологический стек и требования",
        "4. Архитектура SPA",
        "5. Структура проекта frontend",
        "6. Конфигурация, сборка и развёртывание",
        "7. Интеграция с API",
        "8. Аутентификация и разграничение доступа",
        "9. Экраны приложения",
        "10. UI-kit, стили и адаптивность",
        "11. Качество кода и проверки",
        "12. Технический долг и план развития",
        "Приложение A. Карта компонентов и вызовов API",
        "Приложение B. Команды и переменные окружения",
        "Приложение C. Диагностика типовых проблем",
        "Приложение D. Глоссарий предметной области и статусов",
    ):
        para(document, item, size=11.5, space_after=3)

    page_break(document)

    # ------------------------------------------------------------------ 1
    heading(document, "1. Назначение документа и область действия", 1)
    para(
        document,
        "Документ описывает клиентскую часть MedInsurance в объёме инкремента v0.1: "
        "архитектуру одностраничного приложения, работу с API, разграничение доступа в "
        "интерфейсе, каждый экран, правила UI-kit и приёмы сборки. Он адресован frontend-"
        "разработчику и дизайнеру: по нему можно добавить экран или действие, не нарушив "
        "структуру приложения и контракт с backend.",
    )
    table(
        document,
        ["Что описывается", "Что не входит в документ"],
        [
            ["SPA, маршрутизация, работа с API, экраны, стили",
             "Backend API и схема БД — отдельный документ по backend"],
            ["Реализованное поведение v0.1",
             "Очереди, загрузка файлов и уведомления (Спринт 2)"],
            ["Локальная разработка и Docker-сборка",
             "Публикация в CDN, мониторинг, аналитика"],
            ["Правила UI-kit и адаптивности",
             "Маркетинговые тексты и бренд-гайд компании"],
        ],
        [8.5, 8.5],
        font_size=9.3,
    )

    # ------------------------------------------------------------------ 2
    heading(document, "2. Пользователи и сценарии", 1)
    para(
        document,
        "Интерфейс строится вокруг роли пользователя: одни и те же экраны показывают разные "
        "действия, а недоступные разделы не отображаются в навигации. Ниже — сценарии, "
        "реализованные в v0.1.",
    )
    table(
        document,
        ["Роль", "Сценарий в v0.1", "Ключевые экраны"],
        [
            ["Пациент", "Входит, смотрит свои полисы и заявки, создаёт и правит черновик",
             "Мои заявки, Новый черновик, Карточка заявки"],
            ["Оператор", "Просматривает справочник полисов (без изменения) и карточку заявки",
             "Полисы, Карточка заявки"],
            ["Врач-эксперт", "Открывает карточку заявки и изучает историю",
             "Рабочий стол, Карточка заявки"],
            ["Финансист", "Роль присутствует; финансовые действия появятся в Спринте 3",
             "Рабочий стол"],
            ["Администратор", "Управляет справочником полисов и привязывает их пациентам",
             "Полисы, Рабочий стол"],
        ],
        [3.0, 8.6, 5.4],
        font_size=9.0,
    )
    code(
        document,
        "Пациент:  вход → «Мои заявки» → «Новый черновик» → карточка → «Изменить»\n"
        "Оператор: вход → «Полисы» (чтение) → карточка заявки по ссылке\n"
        "Админ:    вход → «Полисы» → «Новый полис» → выбор пациента → сохранение",
    )

    # ------------------------------------------------------------------ 3
    heading(document, "3. Технологический стек и требования", 1)
    table(
        document,
        ["Компонент", "Версия", "Роль"],
        [
            ["React", "18.3.1", "Библиотека интерфейса"],
            ["React DOM", "18.3.1", "Рендеринг в браузере"],
            ["React Router", "6.30.6", "Клиентская маршрутизация и guard'ы"],
            ["axios", "1.20.0", "HTTP-клиент, интерсепторы"],
            ["TypeScript", "5.9.3", "Строгая типизация"],
            ["Vite", "6.4.4", "Dev-сервер и production-сборка"],
            ["@vitejs/plugin-react", "4.7.0", "JSX/Fast Refresh"],
            ["Node.js", "20+ (проверено на 24)", "Среда сборки"],
            ["pnpm", "10+ (проверено на 11.28.5)", "Пакетный менеджер"],
            ["nginx", "1.27-alpine (runtime)", "Раздача статики и прокси API"],
            ["Vitest", "3.2", "Unit-тесты (jsdom)"],
            ["Testing Library", "React 16 / jest-dom 6", "Тестирование компонентов"],
            ["ESLint / Prettier", "9.x / 3.x", "Линтинг и форматирование"],
        ],
        [4.4, 5.4, 7.2],
        font_size=9.0,
    )
    callout(
        document,
        "Почему pnpm с плоской раскладкой",
        "В pnpm-workspace.yaml задано nodeLinker: hoisted. Плоский node_modules избавляет от "
        "junction-ссылок, которые на Windows в некоторых средах не разрешаются, и убирает класс "
        "ошибок «Cannot find package». Тот же режим используется при сборке образа в Docker.",
    )

    # ------------------------------------------------------------------ 4
    heading(document, "4. Архитектура SPA", 1)
    para(
        document,
        "Приложение разделено на четыре слоя: точка входа и маршрутизация, слой работы с API, "
        "слой аутентификации и разграничения доступа, слой представления (layout и страницы). "
        "Стили вынесены в единый файл дизайн-токенов и компонентов.",
    )
    code(
        document,
        "main.tsx\n"
        "  └─ <App/>\n"
        "       ├─ <BrowserRouter>\n"
        "       └─ <AuthProvider>            состояние сессии, токен, профиль\n"
        "            └─ <Routes>\n"
        "                 ├─ /login, /register   (PublicOnlyRoute)\n"
        "                 └─ <ProtectedRoute>    (проверка входа и роли)\n"
        "                      └─ <AppLayout>    sidebar + header + <Outlet/>\n"
        "                           └─ страницы: Dashboard, Policies, Claims, ClaimForm, ClaimDetail\n\n"
        "api/client.ts   axios, baseURL, JWT-интерсептор, разбор ошибок\n"
        "api/*.ts        функции запросов по ресурсам (auth, policies, claims)\n"
        "auth/*          AuthContext, ProtectedRoute, роли и форматтеры\n"
        "pages/*         экраны и локальное состояние\n",
    )
    heading(document, "4.1. Поток данных при входе", 2)
    bullets(
        document,
        [
            "LoginPage вызывает signIn(email, password) из AuthContext.",
            "signIn отправляет форму на POST /auth/login и получает access_token и профиль.",
            "Токен сохраняется в sessionStorage (ключ medinsurance.access_token), профиль — в "
            "состоянии контекста.",
            "Пользователь перенаправляется на стартовую страницу своей роли (ROLE_HOME).",
            "При перезагрузке AuthProvider вызывает GET /auth/me с Bearer-токеном и "
            "восстанавливает сессию; при ошибке токен удаляется.",
            "Любой ответ 401 перехватывается axios: токен удаляется, событие "
            "medinsurance:unauthorized сбрасывает пользователя, ProtectedRoute уводит на /login.",
        ],
        numbered=True,
    )
    code(
        document,
        "// api/client.ts (фрагмент)\n"
        "api.interceptors.request.use((config) => {\n"
        "  const token = getStoredToken();\n"
        "  if (token) config.headers.Authorization = `Bearer ${token}`;\n"
        "  return config;\n"
        "});\n\n"
        "api.interceptors.response.use(\n"
        "  (response) => response,\n"
        "  (error) => {\n"
        "    if (error.response?.status === 401 && getStoredToken()) {\n"
        "      setStoredToken(null);\n"
        "      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));\n"
        "    }\n"
        "    return Promise.reject(error);\n"
        "  },\n"
        ");",
    )
    heading(document, "4.2. Маршруты", 2)
    table(
        document,
        ["Путь", "Компонент", "Доступ", "Поведение"],
        [
            ["/", "Navigate", "—", "Переход на /dashboard"],
            ["/login", "LoginPage", "только гость", "Авторизованного уводит на /dashboard"],
            ["/register", "RegisterPage", "только гость", "После успеха — /login с сообщением"],
            ["/dashboard", "DashboardPage", "любая роль", "Сводка и действия по роли"],
            ["/policies", "PoliciesPage", "admin, operator", "Справочник полисов"],
            ["/claims", "ClaimsPage", "любая роль", "Свои заявки; staff — поиск заявки по номеру/ID"],
            ["/claims/new", "ClaimFormPage", "patient", "Создание черновика"],
            ["/claims/:id/edit", "ClaimFormPage", "patient", "Правка своего черновика"],
            ["/claims/:id", "ClaimDetailPage", "авторизованные", "Карточка; доступ проверяет API"],
            ["*", "NotFoundPage", "—", "Страница 404"],
        ],
        [3.8, 3.8, 3.6, 5.8],
        font_size=8.8,
    )
    para(
        document,
        "Маршруты описаны декларативно в App.tsx. Защита вложенная: сначала ProtectedRoute "
        "проверяет вход, затем дочерний ProtectedRoute с массивом ролей ограничивает раздел. "
        "Это даёт две разные реакции: неавторизованного уводит на /login, авторизованного без "
        "прав — на страницу 403.",
    )
    para(
        document,
        "Разделы «Полисы» и «Заявки» загружаются лениво (React.lazy + Suspense): при первом "
        "переходе показывается индикатор «Загружаем раздел…», дальше чанк берётся из кеша. "
        "Вход, регистрация и рабочий стол остаются в основном бандле, поэтому старт приложения "
        "не ждёт тяжёлых экранов.",
    )

    heading(document, "4.3. Общие компоненты и устойчивость", 2)
    table(
        document,
        ["Модуль", "Назначение"],
        [
            ["shared/ErrorBoundary.tsx", "Ловит ошибки рендера: сообщение и кнопки «На рабочий стол» "
                                         "и «Обновить страницу» вместо белого экрана"],
            ["shared/Modal.tsx", "Модальное окно: закрытие по Esc, ловушка фокуса, возврат фокуса "
                                 "на элемент, который открыл окно"],
            ["shared/StatusBadge.tsx", "Единый бейдж статуса полиса и заявки (цвет по data-status)"],
            ["shared/EmptyState.tsx", "Единое пустое состояние списков с заголовком и действием"],
            ["shared/useDebouncedValue.ts", "Задержка 300 мс для поиска и выбора пациента"],
            ["shared/claimNumber.ts", "Разбор ввода «CLM-ГГГГ-NNNNNN» или ID в идентификатор заявки"],
            ["api/cancel.ts", "Отличение отменённого запроса от ошибки"],
        ],
        [5.2, 11.8],
        font_size=9.0,
    )
    para(
        document,
        "Списки и поиск отменяют устаревшие запросы через AbortController: при смене фильтра или "
        "размонтировании компонента старый ответ не перезаписывает актуальные данные. Отмена не "
        "показывается пользователю как ошибка.",
    )
    heading(document, "4.4. Тестирование интерфейса", 2)
    para(
        document,
        "Настроен Vitest с окружением jsdom и Testing Library. Покрыты три критичных участка: "
        "разбор ошибок API (401/403/404/409/422, сеть, таймаут), guard ролей (гость, запрещённая "
        "и разрешённая роль) и валидация формы черновика (услуга короче 5 символов, "
        "отрицательная сумма). Итого 19 проверок; запуск — pnpm test.",
    )

    # ------------------------------------------------------------------ 5
    heading(document, "5. Структура проекта frontend", 1)
    code(
        document,
        "frontend/\n"
        "├── src/\n"
        "│   ├── main.tsx              точка входа, монтирование в #root\n"
        "│   ├── App.tsx               BrowserRouter, AuthProvider, lazy-маршруты, ErrorBoundary\n"
        "│   ├── types.ts              типы API (зеркало Pydantic-схем)\n"
        "│   ├── vite-env.d.ts         типы import.meta.env\n"
        "│   ├── api/\n"
        "│   │   ├── client.ts         axios, JWT, разбор ошибок, событие 401\n"
        "│   │   ├── cancel.ts         isRequestCanceled для AbortSignal\n"
        "│   │   ├── auth.ts           login, register, me, users\n"
        "│   │   ├── policies.ts       список, свои полисы, CRUD\n"
        "│   │   └── claims.ts         список, карточка, создание, правка\n"
        "│   ├── auth/\n"
        "│   │   ├── AuthContext.tsx   сессия, AuthProvider\n"
        "│   │   ├── context.ts        контекст и useAuth (без компонентов)\n"
        "│   │   ├── ProtectedRoute.tsx guard входа и ролей, PublicOnlyRoute\n"
        "│   │   └── roles.ts          подписи ролей и статусов, форматтеры\n"
        "│   ├── shared/\n"
        "│   │   ├── ErrorBoundary.tsx  граница ошибок с возвратом на рабочий стол\n"
        "│   │   ├── Modal.tsx         Esc, ловушка и возврат фокуса\n"
        "│   │   ├── StatusBadge.tsx   единый бейдж статуса\n"
        "│   │   ├── EmptyState.tsx    единое пустое состояние\n"
        "│   │   ├── claimNumber.ts    «CLM-ГГГГ-NNNNNN» или ID → id\n"
        "│   │   └── useDebouncedValue.ts  задержка поиска 300 мс\n"
        "│   ├── test/setup.ts         матчеры jest-dom для Vitest\n"
        "│   ├── layout/\n"
        "│   │   └── AppLayout.tsx     sidebar, header, Suspense, выход\n"
        "│   ├── pages/\n"
        "│   │   ├── LoginPage.tsx\n"
        "│   │   ├── RegisterPage.tsx\n"
        "│   │   ├── DashboardPage.tsx\n"
        "│   │   ├── PoliciesPage.tsx  поиск, асинхронный выбор пациента, модалка\n"
        "│   │   ├── ClaimsPage.tsx    свои заявки / поиск заявки для staff\n"
        "│   │   ├── ClaimFormPage.tsx\n"
        "│   │   ├── claimFormValidation.ts  проверки формы (для тестов)\n"
        "│   │   ├── ClaimDetailPage.tsx\n"
        "│   │   └── NotFoundPage.tsx\n"
        "│   └── styles/global.css     токены, компоненты, адаптив\n"
        "├── index.html, vite.config.ts, vitest.config.ts, tsconfig.json\n"
        "├── eslint.config.js, .prettierrc.json, .prettierignore\n"
        "├── package.json, pnpm-lock.yaml, pnpm-workspace.yaml, .npmrc\n"
        "├── Dockerfile, nginx.conf, .dockerignore, .env.example\n",
    )

    # ------------------------------------------------------------------ 6
    heading(document, "6. Конфигурация, сборка и развёртывание", 1)
    heading(document, "6.1. Переменные окружения", 2)
    table(
        document,
        ["Переменная", "По умолчанию", "Назначение"],
        [
            ["VITE_API_BASE_URL", "http://localhost:8000", "Базовый URL API"],
            ["VITE_API_BASE_URL (Docker)", "пусто", "Запросы на тот же origin, проксирует nginx"],
            ["VITE_SHOW_DEMO_CREDENTIALS", "false", "Показывать демо-учётки вне dev-режима"],
        ],
        [6.2, 4.4, 6.4],
        font_size=9.0,
    )
    para(
        document,
        "Vite встраивает переменные с префиксом VITE_ в сборку на этапе компиляции, поэтому "
        "изменение требует пересборки. Пустая строка — валидное значение: axios будет "
        "использовать относительные пути.",
    )
    heading(document, "6.2. Скрипты pnpm", 2)
    table(
        document,
        ["Команда", "Что делает"],
        [
            ["pnpm dev", "Dev-сервер Vite на http://localhost:5173"],
            ["pnpm build", "Проверка типов (tsc --noEmit) и production-сборка в dist/"],
            ["pnpm preview", "Локальный просмотр собранной версии"],
            ["pnpm typecheck", "Только проверка типов"],
            ["pnpm lint", "ESLint 9 (flat config) для TS/React"],
            ["pnpm format / format:check", "Форматирование Prettier и проверка стиля"],
            ["pnpm test / test:watch", "Unit-тесты Vitest (19 проверок)"],
            ["pnpm generate:types", "Типы из OpenAPI в src/api/schema.d.ts (types.ts не меняется)"],
        ],
        [4.6, 12.4],
        font_size=9.3,
    )
    callout(
        document,
        "Проверка типов — часть сборки",
        "Скрипт build выполняет tsc --noEmit перед vite build: сборка не начнётся, если есть "
        "ошибка типов. Это защищает от ситуации, когда dev-сервер работает, а production-образ "
        "падает.",
    )
    heading(document, "6.3. Docker и nginx", 2)
    para(
        document,
        "Образ собирается в два этапа: node:22-alpine выполняет pnpm install и pnpm build, "
        "затем dist/ копируется в nginx:1.27-alpine. Nginx раздаёт SPA с fallback на index.html "
        "и проксирует на backend префиксы /auth, /claims, /policies, /health, /docs, /redoc, "
        "/openapi.json — поэтому фронтенд и API живут на одном origin, и CORS в Docker не нужен.",
    )
    code(
        document,
        "server {\n"
        "    location ~ ^/(auth|claims|policies|health|docs|redoc|openapi\\.json) {\n"
        "        proxy_pass http://backend:8000;\n"
        "    }\n"
        "    location /assets/ { expires 30d; }\n"
        "    location / { try_files $uri $uri/ /index.html; }\n"
        "}",
    )
    para(
        document,
        "Важно: конфигурация pnpm (pnpm-workspace.yaml, .npmrc) копируется в образ до "
        "pnpm install, иначе установка завершается ошибкой ERR_PNPM_IGNORED_BUILDS. "
        "Каталоги node_modules, dist и .env исключены через .dockerignore — иначе в Linux-образ "
        "попадают Windows-зависимости.",
    )
    para(
        document,
        "Демо-учётки в контейнере скрыты по умолчанию. Чтобы показать блок на демонстрации, "
        "соберите образ с build-arg: VITE_SHOW_DEMO_CREDENTIALS=true docker compose build frontend "
        "(значение также можно задать в .env как VITE_SHOW_DEMO_CREDENTIALS=true). Обычная "
        "сборка блока не содержит — строка вырезается на этапе сборки.",
    )

    # ------------------------------------------------------------------ 7
    heading(document, "7. Интеграция с API", 1)
    para(
        document,
        "Все запросы идут через единственный экземпляр axios. Функции в api/*.ts не содержат "
        "состояния: они принимают параметры, возвращают типизированные данные и пробрасывают "
        "ошибку наверх — страница решает, как её показать.",
    )
    table(
        document,
        ["Модуль", "Функция (сигнатура)", "Эндпоинт", "Где используется"],
        [
            ["api/auth.ts", "login(email, password)", "POST /auth/login", "LoginPage, AuthContext"],
            ["api/auth.ts", "register(payload)", "POST /auth/register", "RegisterPage"],
            ["api/auth.ts", "fetchMe(signal?)", "GET /auth/me", "AuthContext (восстановление сессии)"],
            ["api/auth.ts", "fetchUsers({ page?, size?, role?, search? }, signal?)",
             "GET /auth/users", "PoliciesPage: поиск пациента (role=patient, size=50, search)"],
            ["api/policies.ts", "fetchPolicies({ page?, size?, search?, status?, patient_id?, "
                                "include_deleted? }, signal?)", "GET /policies", "PoliciesPage"],
            ["api/policies.ts", "fetchMyPolicies(signal?)", "GET /policies/mine", "ClaimFormPage"],
            ["api/policies.ts", "createPolicy(payload)", "POST /policies", "PoliciesPage"],
            ["api/policies.ts", "updatePolicy(id, payload)", "PATCH /policies/{id}", "PoliciesPage"],
            ["api/policies.ts", "deletePolicy(id)", "DELETE /policies/{id}", "PoliciesPage"],
            ["api/claims.ts", "fetchMyClaims({ page?, size?, status? }, signal?)", "GET /claims",
             "ClaimsPage"],
            ["api/claims.ts", "fetchClaim(id, signal?)", "GET /claims/{id}",
             "ClaimDetailPage, ClaimFormPage"],
            ["api/claims.ts", "createClaim(payload)", "POST /claims", "ClaimFormPage"],
            ["api/claims.ts", "updateClaim(id, payload)", "PATCH /claims/{id}", "ClaimFormPage"],
        ],
        [3.4, 5.6, 4.2, 3.8],
        font_size=8.4,
    )
    para(
        document,
        "Необязательный signal есть у списков и поиска: страницы передают AbortSignal и "
        "отменяют устаревший запрос при смене фильтра или размонтировании. Параметр search у "
        "fetchUsers — это серверный поиск по email и ФИО; других параметров, кроме существующих "
        "page, size, role и search, фронтенд не использует.",
        size=10,
        italic=True,
    )
    heading(document, "7.1. Типы и контракт", 2)
    para(
        document,
        "types.ts повторяет схемы backend: Role, PolicyStatus, ClaimStatus, User, Policy, Claim, "
        "ClaimDetail, ClaimHistoryEntry, Page<T>. Любое изменение Pydantic-схемы должно "
        "сопровождаться правкой типа — расхождение проявится как ошибка TypeScript при "
        "обращении к несуществующему полю.",
    )
    code(
        document,
        "export interface Page<T> {\n"
        "  items: T[]; total: number; page: number; size: number; pages: number;\n"
        "}\n\n"
        "export interface Claim {\n"
        "  id: number; number: string; status: ClaimStatus; author_id: number;\n"
        "  policy_id: number | null; service_description: string | null;\n"
        "  requested_amount: string | null; submitted_at: string | null;\n"
        "  created_at: string; updated_at: string;\n"
        "}",
    )
    heading(document, "7.2. Обработка ошибок", 2)
    para(
        document,
        "getApiErrorMessage(error) приводит любой сбой к понятному тексту: строка detail, "
        "склейка detail[] с путями полей для 422, отдельные сообщения для таймаута и отсутствия "
        "сети. Страницы показывают сообщение в блоке alert--error, не заменяя интерфейс целиком.",
    )
    table(
        document,
        ["Ситуация", "Что видит пользователь"],
        [
            ["401 от API", "Сессия сбрасывается, переход на /login"],
            ["403", "«Недостаточно прав» / страница 403 у защищённого раздела"],
            ["404", "«Не найдено» с предложением вернуться к списку"],
            ["409", "Текст конфликта (email занят, номер занят, заявка уже отправлена)"],
            ["422", "Сообщения по полям формы"],
            ["Таймаут/нет сети", "«Нет соединения с API (…). Проверьте, запущен ли backend»"],
        ],
        [5.0, 12.0],
        font_size=9.2,
    )

    # ------------------------------------------------------------------ 8
    heading(document, "8. Аутентификация и разграничение доступа", 1)
    heading(document, "8.1. AuthContext", 2)
    table(
        document,
        ["Элемент", "Назначение"],
        [
            ["user", "Профиль или null"],
            ["loading", "Пока true, guard'ы показывают индикатор, а не редирект"],
            ["signIn(email, password)", "Логин, сохранение токена и профиля"],
            ["signOut()", "Удаление токена и профиля"],
            ["refresh()", "Повторная загрузка профиля по токену при старте"],
        ],
        [5.4, 11.6],
        font_size=9.2,
    )
    para(
        document,
        "Подписка на событие medinsurance:unauthorized позволяет разлогинить пользователя из "
        "любого места приложения без передачи callback'ов в слой API.",
    )
    heading(document, "8.2. Guard'ы и роли", 2)
    para(
        document,
        "Фрагмент ниже приведён дословно по файлу src/auth/ProtectedRoute.tsx: location берётся "
        "через useLocation(), исходный адрес передаётся в state и используется страницей входа "
        "для возврата после авторизации. Страница 403 рендерится прямо в guard'е (отдельного "
        "компонента Forbidden в проекте нет).",
    )
    code(
        document,
        "export function ProtectedRoute({ roles, children }: ProtectedRouteProps): JSX.Element {\n"
        "  const { user, loading } = useAuth();\n"
        "  const location = useLocation();\n\n"
        "  if (loading) {\n"
        "    return (\n"
        "      <div className=\"page-loader\" role=\"status\">\n"
        "        Проверяем сессию…\n"
        "      </div>\n"
        "    );\n"
        "  }\n\n"
        "  if (!user) {\n"
        "    return <Navigate to=\"/login\" replace state={{ from: location.pathname }} />;\n"
        "  }\n\n"
        "  if (roles && roles.length > 0 && !roles.includes(user.role)) {\n"
        "    const allowed = roles.map((role) => ROLE_LABELS[role]).join(\", \");\n"
        "    return (\n"
        "      <div className=\"forbidden\">\n"
        "        <h1>403 · Доступ запрещён</h1>\n"
        "        <p>\n"
        "          Раздел доступен только ролям: <strong>{allowed}</strong>. Ваша роль —\n"
        "          <strong>{ROLE_LABELS[user.role]}</strong>.\n"
        "        </p>\n"
        "      </div>\n"
        "    );\n"
        "  }\n\n"
        "  return <>{children ?? <Outlet />}</>;\n"
        "}",
    )
    bullets(
        document,
        [
            "Навигация фильтруется по роли: пациент не видит «Полисы», оператор не видит «Новый "
            "черновик».",
            "Прямой переход по закрытому адресу показывает страницу 403 с перечнем допустимых ролей.",
            "Стартовая страница после входа зависит от роли (ROLE_HOME).",
            "Права проверяются на сервере: скрытие кнопки — удобство, а не защита. Любая попытка "
            "вызвать запрещённый эндпоинт вернёт 403.",
        ],
    )

    # ------------------------------------------------------------------ 9
    heading(document, "9. Экраны приложения", 1)
    heading(document, "9.1. Вход", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "Гость"],
            ["Элементы", "Email, пароль, кнопка «Войти», ссылка на регистрацию; блок демо-учёток "
                         "виден только в dev-режиме или при VITE_SHOW_DEMO_CREDENTIALS=true"],
            ["Состояния", "Отправка («Входим…»), ошибка в alert, успешная регистрация — сообщение"],
            ["Действия", "signIn → переход на ROLE_HOME или на страницу, запрошенную до входа"],
            ["API", "POST /auth/login"],
        ],
        [3.6, 13.4],
        font_size=9.0,
    )
    heading(document, "9.2. Регистрация", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "Гость"],
            ["Элементы", "ФИО, email, пароль, повтор пароля, неизменяемое поле «Роль: Пациент»"],
            ["Проверки", "Пароли совпадают, длина ≥ 8, минимум буква и цифра (дублируются сервером)"],
            ["Действия", "register → переход на /login с подставленным email и сообщением"],
            ["API", "POST /auth/register"],
        ],
        [3.6, 13.4],
        font_size=9.0,
    )
    para(
        document,
        "Самостоятельная регистрация ограничена ролью patient: служебные учётные записи создаёт "
        "администратор или seed-скрипт. Это снижает риск повышения привилегий.",
        size=10,
        italic=True,
    )
    heading(document, "9.3. Рабочий стол (DashboardPage)", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "Любая"],
            ["Элементы", "Приветствие, подпись роли, «Доступно в v0.1», «Дальше в плане», "
                         "статичный таймлайн жизненного цикла заявки"],
            ["Действия", "Пациент — «Создать черновик», «Мои заявки»; админ — «Открыть полисы»"],
            ["API", "Нет (данные из AuthContext)"],
        ],
        [3.6, 13.4],
        font_size=9.0,
    )
    heading(document, "9.4. Справочник полисов (PoliciesPage)", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "admin (полный CRUD), operator (чтение)"],
            ["Элементы", "Поиск, фильтр статуса, «Показать удалённые» (admin), таблица, пагинация"],
            ["Колонки", "Номер, пациент, программа, период, лимит, остаток, статус, действия"],
            ["Модальная форма", "Номер, пациент (select), программа, страховая, даты, лимит, статус, "
                                "комментарий"],
            ["Проверки", "Обязательные поля, дата окончания ≥ начала, неотрицательный лимит"],
            ["Действия", "Создать, изменить, удалить (с подтверждением, soft delete)"],
            ["API", "GET/POST/PATCH/DELETE /policies, GET /auth/users (выбор пациента)"],
        ],
        [3.8, 13.2],
        font_size=9.0,
    )
    para(
        document,
        "Пациент выбирается асинхронно: поле поиска отправляет GET /auth/users с параметрами "
        "role=patient, size=50 и search (пустая строка не передаётся). Ввод задерживается на "
        "300 мс (useDebouncedValue), предыдущий запрос отменяется через AbortController, а отмена "
        "не показывается как ошибка (api/cancel.ts). Если справочник недоступен, список "
        "результатов остаётся пустым с подсказкой «Пациенты не найдены», таблица полисов при "
        "этом продолжает работать — деградация частичная.",
        size=10,
        italic=True,
    )
    heading(document, "9.5. Мои заявки (ClaimsPage)", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "patient — список своих заявок; staff — поиск заявки по номеру или ID"],
            ["Элементы", "Кнопка «Новый черновик», фильтр статуса, таблица, пагинация; для staff — "
                         "поле «Номер или ID заявки» и кнопка «Открыть заявку»"],
            ["Колонки", "Номер, статус, услуга, сумма, дата создания, действия"],
            ["Состояния", "Загрузка, пустой список с призывом создать черновик, ошибка"],
            ["API", "GET /claims?page&size&status, GET /claims/{id} (переход в карточку)"],
        ],
        [3.6, 13.4],
        font_size=9.0,
    )
    heading(document, "9.6. Форма черновика (ClaimFormPage)", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "patient"],
            ["Режимы", "Создание (/claims/new) и правка (/claims/:id/edit)"],
            ["Элементы", "Полис (select — только свои), услуга, диагноз, сумма, комментарий"],
            ["Проверки", "Услуга ≥ 5 символов, сумма ≥ 0 и число; ошибки показываются у поля"],
            ["Логика", "При правке данные загружаются; если статус не DRAFT — форма блокируется "
                       "сообщением"],
            ["Действия", "Создать/сохранить → переход в карточку; «Отмена» → список"],
            ["API", "GET /policies/mine, POST /claims, GET/PATCH /claims/{id}"],
        ],
        [3.8, 13.2],
        font_size=9.0,
    )
    heading(document, "9.7. Карточка заявки (ClaimDetailPage)", 2)
    table(
        document,
        ["Параметр", "Описание"],
        [
            ["Роль", "Автор или staff-роль (проверяет API)"],
            ["Элементы", "Номер, статус, дата создания/обновления, данные заявки, карточка полиса, "
                         "история изменений, кнопка «Изменить черновик», а также неактивные блоки "
                         "«Документы» (Спринт 2) и «Финансовый блок» (Спринт 3)"],
            ["Логика", "Кнопка правки видна только автору и только для DRAFT; информационные блоки "
                       "не содержат действий"],
            ["Состояния", "Загрузка, 404/403 с кнопкой возврата, пустая история"],
            ["API", "GET /claims/{id}"],
            ["Замечание", "Ответ на 403 показывается в карточке, а не в общем guard'е: право на "
                          "конкретную заявку проверяет сервер"],
        ],
        [3.8, 13.2],
        font_size=9.0,
    )
    heading(document, "9.8. Страницы 403 и 404", 2)
    para(
        document,
        "403 показывает перечень ролей, которым доступен раздел, и текущую роль пользователя. "
        "404 предлагает вернуться на рабочий стол. Обе страницы не раскрывают данные и не "
        "содержат ссылок на закрытые разделы.",
    )

    # ------------------------------------------------------------------ 10
    heading(document, "10. UI-kit, стили и адаптивность", 1)
    para(
        document,
        "Стили собраны в одном файле global.css: CSS-переменные задают палитру, радиусы, тени и "
        "типографику, ниже — компоненты (кнопки, поля, таблицы, бейджи, алерты, таймлайн, "
        "модальное окно, пагинация, пустое состояние). Отдельной библиотеки компонентов нет: "
        "для объёма v0.1 это лишняя зависимость.",
    )
    table(
        document,
        ["Токен", "Значение", "Где применяется"],
        [
            ["--color-primary", "#0f6b8f", "Кнопки, ссылки, активная навигация"],
            ["--color-bg / surface", "#f4f7fb / #ffffff", "Фон страницы и карточек"],
            ["--color-border", "#dbe4ef", "Границы таблиц, полей, карточек"],
            ["--color-success / danger", "#1f7a4d / #b02a37", "Статусы и ошибки"],
            ["--radius-sm/md/lg", "8 / 12 / 18 px", "Поля, кнопки, карточки"],
            ["--shadow-md", "0 10px 30px rgba(…)", "Карточки авторизации и модальные окна"],
            ["--font-sans / mono", "Inter/Segoe UI · JetBrains Mono/Consolas", "Текст и код"],
        ],
        [4.6, 5.4, 7.0],
        font_size=8.8,
    )
    heading(document, "10.1. Статусы и бейджи", 2)
    para(
        document,
        "Бейдж — элемент span с атрибутом data-status. Цвет задаётся в CSS по значению статуса, "
        "поэтому разметка не зависит от палитры: DRAFT и EXPIRED — серые, SUBMITTED — синий, "
        "POLICY_CHECK_OK — индиго, MEDICAL_REVIEW и FINANCE_REVIEW — жёлтые, APPROVED, ACTIVE, "
        "PAID — зелёные, REJECTED и BLOCKED — красные. Подписи вынесены в roles.ts.",
    )
    heading(document, "10.2. Адаптивность", 2)
    table(
        document,
        ["Ширина", "Поведение"],
        [
            ["≥ 1025 px", "Боковая панель слева, таблицы на всю ширину"],
            ["≤ 1024 px", "Навигация становится верхней панелью, отступы уменьшаются"],
            ["≤ 720 px", "Скрывается email пользователя, карточки в одну колонку, details в столбик"],
            ["Любая", "Таблицы прокручиваются горизонтально, минимальная ширина 720 px"],
        ],
        [4.0, 13.0],
        font_size=9.2,
    )
    heading(document, "10.3. Доступность", 2)
    bullets(
        document,
        [
            "Семантические элементы: nav с aria-label, таблица с th, кнопки type=button.",
            "У форм есть label, связанный с полем; ошибки объявляются role=alert.",
            "Модальное окно: role=dialog, aria-modal, aria-labelledby; закрытие по Esc и клику вне "
            "окна, фокус удерживается внутри и возвращается на открывшую кнопку.",
            "Индикаторы загрузки помечены role=status.",
            "Фокус виден: у полей и кнопок задан контрастный outline.",
        ],
    )

    # ------------------------------------------------------------------ 11
    heading(document, "11. Качество кода и проверки", 1)
    table(
        document,
        ["Правило", "Как обеспечено"],
        [
            ["Строгая типизация", "strict, noUnusedLocals, noUnusedParameters"],
            ["Проверка типов", "tsc --noEmit в скриптах build/typecheck"],
            ["Единый слой API", "Все запросы через api/*.ts, без fetch в компонентах"],
            ["Разделение ответственности", "Страница — состояние и разметка, api — запросы, "
                                            "auth — сессия, styles — внешний вид"],
            ["Отсутствие дублирования", "Форматтеры денег/дат и подписи — в roles.ts"],
            ["Error handling", "Каждая страница имеет состояние ошибки и пустое состояние"],
        ],
        [5.2, 11.8],
        font_size=9.0,
    )
    para(
        document,
        "В v0.1 добавлены 19 автоматических тестов (Vitest + Testing Library): разбор ошибок API "
        "для 401/403/404/409/422, сети и таймаута; guard ролей (гость, запрещённая и разрешённая "
        "роль); валидация формы черновика. Дополнительно настроены ESLint 9 и Prettier, проверки "
        "входят в CI. Остаются UI- и E2E-тесты — они вынесены в технический долг.",
        size=10,
        italic=True,
    )

    # ------------------------------------------------------------------ 12
    heading(document, "12. Технический долг и план развития", 1)
    table(
        document,
        ["Область", "Долг", "План"],
        [
            ["Безопасность", "Токен в sessionStorage (XSS-риск сохраняется); демо-учётки скрыты в "
                             "production-сборке",
             "Рассмотреть httpOnly-cookie при появлении backend-сессий"],
            ["Аутентификация", "Нет refresh-токена и авто-продления сессии",
             "Спринт 2: refresh и беззвучное продление"],
            ["Тесты", "19 unit-тестов; нет UI- и E2E-проверок",
             "React Testing Library для страниц, затем Playwright"],
            ["Инструменты", "CI настроен, но не запускался в удалённом репозитории",
             "Проверить workflow после публикации на GitHub"],
            ["Архитектура", "Глобальный CSS без изоляции",
             "CSS Modules или utility-подход; ErrorBoundary уже добавлен"],
            ["UX", "Поиск с debounce 300 мс, но без отмены на сервере при потере сети",
             "Повторить запрос по кнопке при ошибке"],
            ["Функциональность", "Нет очередей, файлов, уведомлений, финансов",
             "Спринт 2: очереди, загрузка файлов, колокольчик; Спринт 3: финансы и Recharts"],
            ["Локализация", "Только русский язык, тексты в компонентах",
             "i18n при необходимости"],
        ],
        [3.4, 7.6, 6.0],
        font_size=8.6,
    )
    callout(
        document,
        "Приоритет на Спринт 2",
        "Очереди заявок для оператора и врача, карточка с действиями по статусу, загрузка "
        "документов drag&drop, уведомления с poll каждые 30 секунд. Перед началом работы "
        "согласовать API-контракты и макеты с backend и дизайном.",
        fill="FFF4E5",
    )

    page_break(document)

    # ------------------------------------------------------------- appendices
    heading(document, "Приложение A. Карта компонентов и вызовов API", 1)
    table(
        document,
        ["Файл", "Ответственность", "API"],
        [
            ["main.tsx", "Монтирование приложения", "—"],
            ["App.tsx", "Маршруты, провайдеры, lazy-загрузка, ErrorBoundary", "—"],
            ["api/client.ts", "axios, токен, ошибки", "все запросы"],
            ["api/cancel.ts", "Отличение отмены от ошибки", "—"],
            ["api/auth.ts", "Аутентификация и пользователи", "/auth/*"],
            ["api/policies.ts", "Полисы", "/policies*"],
            ["api/claims.ts", "Заявки", "/claims*"],
            ["auth/AuthContext.tsx", "Сессия и профиль", "GET /auth/me"],
            ["auth/context.ts", "Контекст и хук useAuth", "—"],
            ["auth/ProtectedRoute.tsx", "Guard входа и ролей", "—"],
            ["auth/roles.ts", "Подписи, форматтеры, ROLE_HOME", "—"],
            ["shared/ErrorBoundary.tsx", "Граница ошибок рендера", "—"],
            ["shared/Modal.tsx", "Esc, ловушка фокуса", "—"],
            ["shared/StatusBadge.tsx", "Бейдж статуса", "—"],
            ["shared/EmptyState.tsx", "Пустое состояние", "—"],
            ["shared/useDebouncedValue.ts", "Задержка поиска", "—"],
            ["shared/claimNumber.ts", "Номер/ID заявки → id", "—"],
            ["layout/AppLayout.tsx", "Навигация, header, Suspense, выход", "—"],
            ["pages/LoginPage.tsx", "Вход; демо-учётки только в dev", "POST /auth/login"],
            ["pages/RegisterPage.tsx", "Регистрация", "POST /auth/register"],
            ["pages/DashboardPage.tsx", "Сводка по роли", "—"],
            ["pages/PoliciesPage.tsx", "CRUD, поиск, выбор пациента", "/policies, /auth/users"],
            ["pages/ClaimsPage.tsx", "Свои заявки; поиск заявки для staff", "GET /claims, GET /claims/{id}"],
            ["pages/ClaimFormPage.tsx", "Черновик", "/claims, /policies/mine"],
            ["pages/claimFormValidation.ts", "Проверки формы (тестируемые)", "—"],
            ["pages/ClaimDetailPage.tsx", "Карточка, история, блоки Спринтов 2–3", "GET /claims/{id}"],
            ["styles/global.css", "Дизайн-токены и компоненты", "—"],
        ],
        [5.4, 7.6, 4.0],
        font_size=8.6,
    )

    heading(document, "Приложение B. Команды и переменные окружения", 1)
    table(
        document,
        ["Команда / параметр", "Назначение"],
        [
            ["pnpm install", "Установка зависимостей (плоская раскладка)"],
            ["pnpm dev", "Dev-сервер http://localhost:5173"],
            ["pnpm build", "tsc --noEmit && vite build"],
            ["pnpm preview", "Просмотр собранной версии"],
            ["pnpm typecheck / lint", "Проверка типов и ESLint"],
            ["pnpm format / format:check", "Prettier: форматирование и проверка"],
            ["pnpm test / test:watch", "19 unit-тестов Vitest"],
            ["pnpm generate:types", "Типы из OpenAPI в schema.d.ts"],
            ["VITE_API_BASE_URL", "URL backend; пусто — тот же origin через nginx"],
            ["VITE_SHOW_DEMO_CREDENTIALS", "true — показать демо-учётки в production-сборке"],
            ["docker compose build frontend", "Сборка образа SPA"],
            ["docker compose up -d frontend", "Запуск на http://localhost:8080"],
        ],
        [6.4, 10.6],
        font_size=9.0,
    )

    heading(document, "Приложение C. Диагностика типовых проблем", 1)
    table(
        document,
        ["Симптом", "Причина", "Решение"],
        [
            ["Cannot find package 'picomatch' при сборке",
             "Junction-ссылки pnpm не разрешаются", "nodeLinker: hoisted в pnpm-workspace.yaml"],
            ["ERR_PNPM_IGNORED_BUILDS при pnpm install",
             "Скрипты сборки запрещены, strictDepBuilds включён", "Конфиг pnpm копируется до "
                                                                 "установки; strictDepBuilds: false"],
            ["Сборка падает в Docker, локально работает",
             "В образ попали хостовые node_modules", "Проверить .dockerignore и COPY"],
            ["Белый экран после входа",
             "Истёк токен или API недоступен", "Открыть DevTools → Network, проверить /auth/me"],
            ["404 при обновлении внутренней страницы в dev",
             "Dev-сервер без history fallback", "Использовать /login или перейти из приложения; в "
                                                "production fallback настроен в nginx"],
            ["CORS-ошибка в консоли",
             "VITE_API_BASE_URL указывает на другой origin", "Добавить origin в CORS_ORIGINS или "
                                                              "собирать с пустым базовым URL"],
            ["Ошибка типов при сборке",
             "Изменены Pydantic-схемы без правки types.ts", "Обновить типы и повторить pnpm build"],
            ["Демо-учётки не видны на странице входа",
             "Ожидаемо: production-сборка скрывает блок", "Собрать с VITE_SHOW_DEMO_CREDENTIALS=true "
                                                         "или использовать данные из README"],
            ["Тест падает с «spawn EPERM»",
             "Среда запрещает дочерние процессы esbuild", "Запускать тесты в обычной среде или CI, "
                                                           "не в ограниченной песочнице"],
        ],
        [5.0, 5.2, 6.8],
        font_size=8.4,
    )

    heading(document, "Приложение D. Глоссарий предметной области и статусов", 1)
    table(
        document,
        ["Термин", "Значение"],
        [
            ["ДМС", "Добровольное медицинское страхование: оплата медуслуг по полису"],
            ["Авансовая оплата", "Перечисление аванса медицинской организации по договору"],
            ["Фактовая оплата", "Оплата по факту оказанных услуг на основании реестра"],
            ["Полис", "Документ, закрепляющий лимит и срок покрытия за пациентом"],
            ["Лимит покрытия", "Максимальная сумма, доступная по полису"],
            ["Заявка (claim)", "Обращение за медицинской услугой с документами и историей"],
            ["Медэкспертиза", "Проверка обоснованности услуги врачом-экспертом"],
            ["Реестр", "Сводный список услуг/оплат для медицинской организации"],
            ["DRAFT", "Черновик: заполняется пациентом, доступен правке"],
            ["SUBMITTED", "Отправлена: ожидает оператора (Спринт 2)"],
            ["POLICY_CHECK_OK", "Полис подтверждён (Спринт 2)"],
            ["APPROVED / REJECTED", "Одобрена или отклонена врачом-экспертом (Спринт 2)"],
            ["FINANCE_REVIEW / PAID", "Финансовый анализ и оплата (Спринт 3)"],
        ],
        [4.6, 12.4],
        font_size=8.8,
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
