"""Генерация отчётной документации Спринта 1 проекта MedInsurance (docx).

Скрипт создаёт два документа в каталоге ``docs/``:

* ``Отчёт_Спринт1_2026-10-17.docx`` — сводный отчёт о выполненном инкременте v0.1;
* ``Сценарий_тестирования_Спринт1_2026-10-17.docx`` — сценарий ручной проверки.

Запуск::

    backend/../.venv/Scripts/python.exe docs/generate_docs.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DOCS_DIR = Path(__file__).resolve().parent
REPORT_DATE = "17.10.2026"
REPORT_YEAR = "2026"
REPORT_FILE_NAME = f"Отчёт_Спринт1_{REPORT_DATE.replace('.', '-')}.docx"
SCENARIO_FILE_NAME = f"Сценарий_тестирования_Спринт1_{REPORT_DATE.replace('.', '-')}.docx"
TEAM = "Гобозов Г.А., Герасимов Р.В., Чубаров А.Р., Попов В.В."
GROUP = "М-РИТ-25-1"
SUPERVISOR = "доцент Домашнев П.А."

INK = RGBColor(0x1F, 0x38, 0x64)
ACCENT = RGBColor(0x2E, 0x54, 0x96)
MUTED = RGBColor(0x59, 0x59, 0x59)
HEADER_FILL = "D9E2F3"
TOTAL_WIDTH_CM = 17.0


# --------------------------------------------------------------------------- helpers


def _shade(cell, fill: str) -> None:
    """Залить ячейку цветом."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _fixed_layout(table) -> None:
    """Зафиксировать ширину колонок таблицы."""
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)


def _repeat_header(row) -> None:
    """Повторять строку заголовка на каждой странице."""
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _no_row_split(row) -> None:
    """Запретить разрыв строки таблицы между страницами."""
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    cant_split.set(qn("w:val"), "true")
    tr_pr.append(cant_split)


def _page_number_footer(section, label: str) -> None:
    """Добавить колонтитул с номером страницы."""
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(label)
    run.font.size = Pt(8.5)
    run.font.color.rgb = MUTED
    run.font.name = "Times New Roman"

    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")

    number_run = paragraph.add_run()
    number_run.font.size = Pt(8.5)
    number_run.font.color.rgb = MUTED
    number_run._r.append(field_begin)
    number_run._r.append(instruction)
    number_run._r.append(field_end)


def _running_header(section, text: str) -> None:
    """Добавить верхний колонтитул с названием документа."""
    header = section.header
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run(text)
    run.font.size = Pt(8.5)
    run.font.name = "Times New Roman"
    run.font.color.rgb = MUTED


def setup_document(title: str, subject: str) -> Document:
    """Создать документ с общими настройками страницы, стилей и свойств."""
    document = Document()

    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)
    section.different_first_page_header_footer = True

    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    heading_specs = {
        "Heading 1": (16, INK, 18, 8),
        "Heading 2": (13.5, ACCENT, 14, 6),
        "Heading 3": (12, INK, 10, 4),
    }
    for style_name, (size, color, before, after) in heading_specs.items():
        style = document.styles[style_name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.font.italic = False
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    properties = document.core_properties
    properties.title = title
    properties.subject = subject
    properties.author = "Команда MedInsurance"
    properties.last_modified_by = "Команда MedInsurance"
    properties.category = "Отчётность по проекту"
    properties.comments = f"Спринт 1 (инкремент v0.1), дата документа {REPORT_DATE}"
    properties.created = datetime(2026, 10, 17, 18, 40)
    properties.modified = datetime(2026, 10, 17, 18, 40)
    return document


def heading(document: Document, text: str, level: int = 1) -> None:
    """Добавить заголовок."""
    document.add_heading(text, level=level)


def para(document: Document, text: str, *, size: float = 12, italic: bool = False,
         bold: bool = False, color: RGBColor | None = None, align=None,
         space_after: float = 6, space_before: float = 0) -> None:
    """Добавить абзац обычного текста."""
    paragraph = document.add_paragraph()
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.italic = italic
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    if align is not None:
        paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.space_before = Pt(space_before)


def bullets(document: Document, items: list[str], *, numbered: bool = False) -> None:
    """Добавить список."""
    style = "List Number" if numbered else "List Bullet"
    for item in items:
        paragraph = document.add_paragraph(item, style=style)
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.paragraph_format.left_indent = Cm(0.9)
        # Выравнивание по ширине в коротких пунктах даёт «рваные» пробелы.
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT


def table(document: Document, headers: list[str], rows: list[list[str]],
          widths: list[float] | None = None, *, font_size: float = 9.5,
          center_columns: tuple[int, ...] = ()) -> None:
    """Добавить таблицу с залитым заголовком."""
    table_obj = document.add_table(rows=1, cols=len(headers))
    table_obj.style = "Table Grid"
    table_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    _fixed_layout(table_obj)

    if widths is None:
        widths = [TOTAL_WIDTH_CM / len(headers)] * len(headers)

    header_cells = table_obj.rows[0].cells
    for index, header_text in enumerate(headers):
        cell = header_cells[index]
        cell.text = ""
        paragraph = cell.paragraphs[0]
        run = paragraph.add_run(header_text)
        run.bold = True
        run.font.size = Pt(font_size)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.space_before = Pt(2)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.width = Cm(widths[index])
        _shade(cell, HEADER_FILL)
    _repeat_header(table_obj.rows[0])
    _no_row_split(table_obj.rows[0])

    for row_values in rows:
        new_row = table_obj.add_row()
        _no_row_split(new_row)
        row_cells = new_row.cells
        for index, value in enumerate(row_values):
            cell = row_cells[index]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(value)
            run.font.size = Pt(font_size)
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.space_before = Pt(2)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.CENTER if index in center_columns else WD_ALIGN_PARAGRAPH.LEFT
            )
            cell.width = Cm(widths[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    for column_index, width in enumerate(widths):
        table_obj.columns[column_index].width = Cm(width)

    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.add_run("").font.size = Pt(6)
    spacer.paragraph_format.line_spacing = Pt(8)


def code(document: Document, text: str) -> None:
    """Добавить блок кода."""
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.5)
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.line_spacing = 1.0
    # Выравнивание по ширине растягивает пробелы в моноширинном тексте.
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    p_pr.append(shd)

    run = paragraph.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    run._r.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")


def callout(document: Document, title: str, text: str, fill: str = "EAF1F8") -> None:
    """Добавить выделенный блок (одноячеечная таблица)."""
    table_obj = document.add_table(rows=1, cols=1)
    table_obj.style = "Table Grid"
    _fixed_layout(table_obj)
    _no_row_split(table_obj.rows[0])
    cell = table_obj.rows[0].cells[0]
    cell.width = Cm(TOTAL_WIDTH_CM)
    _shade(cell, fill)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run_title = paragraph.add_run(title)
    run_title.bold = True
    run_title.font.size = Pt(10.5)
    run_title.font.color.rgb = INK
    paragraph.paragraph_format.space_after = Pt(2)

    body = cell.add_paragraph()
    run_text = body.add_run(text)
    run_text.font.size = Pt(10.5)
    body.paragraph_format.space_after = Pt(4)

    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.add_run("").font.size = Pt(6)
    spacer.paragraph_format.line_spacing = Pt(8)


def page_break(document: Document) -> None:
    """Разрыв страницы."""
    document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def title_block(document: Document, report_title: str, subtitle: str, doc_code: str) -> None:
    """Титульная страница."""
    for line in (
        "МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РФ",
        "ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ УЧРЕЖДЕНИЕ",
        "ВЫСШЕГО ОБРАЗОВАНИЯ «ЛИПЕЦКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»",
        "Институт компьютерных наук",
        "Кафедра автоматизированных систем управления",
    ):
        para(document, line, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)

    for _ in range(4):
        para(document, "", space_after=6)

    para(document, "ОТЧЁТ", size=30, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         color=INK, space_after=6)
    para(document, report_title, size=17, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=10)
    para(document, subtitle, size=11.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         color=MUTED, space_after=24)

    meta_rows = [
        ["Документ", doc_code],
        ["Проект", "MedInsurance — система обработки страховых случаев ДМС"],
        ["Инкремент", "v0.1 (Спринт 1 «Фундамент»)"],
        ["Дата", REPORT_DATE],
        ["Версия документа", "1.0"],
        ["Статус", "Готов к приёмке на Sprint Review"],
    ]
    table(document, ["Параметр", "Значение"], meta_rows, [4.5, 12.5], font_size=10)

    team_rows = [
        ["Студенты", TEAM],
        ["Группа", GROUP],
        ["Руководитель", SUPERVISOR],
    ]
    table(document, ["Параметр", "Значение"], team_rows, [4.5, 12.5], font_size=10)

    para(document, "", space_after=30)
    para(document, f"Липецк, {REPORT_YEAR}", size=11, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=0)


# --------------------------------------------------------------------------- report


def build_report() -> Path:
    """Собрать сводный отчёт о выполнении Спринта 1."""
    document = setup_document(
        "Отчёт о выполнении Спринта 1 — MedInsurance, инкремент v0.1",
        "Документация по выполненным задачам Спринта 1",
    )
    _running_header(
        document.sections[0],
        "MedInsurance · Спринт 1 · инкремент v0.1 · " + REPORT_DATE,
    )
    _page_number_footer(document.sections[0], "— ")

    title_block(
        document,
        "о выполнении Спринта 1 проекта MedInsurance",
        "Инкремент v0.1: аутентификация, ролевая модель, схема БД, справочник полисов, "
        "черновик заявки, базовый интерфейс",
        "MED-INS-S1-RPT-1.0",
    )

    page_break(document)

    heading(document, "Содержание", 1)
    contents = [
        "1. Общие сведения о документе",
        "2. Краткое резюме",
        "3. Цель и границы Спринта 1",
        "4. Выполненные задачи",
        "5. Архитектура и технологический стек",
        "6. Модель данных",
        "7. Программный интерфейс (API)",
        "8. Ролевая модель и пользовательский интерфейс",
        "9. Тестирование и результаты проверок",
        "10. Дефекты, обнаруженные при верификации",
        "11. Ограничения и известные проблемы",
        "12. Запуск, демонстрационные данные и проверка",
        "13. Соответствие Definition of Done и регламенту MASTER.md",
        "14. Итоги и следующий шаг",
        "Приложение А. Краткий сценарий ручной проверки",
        "Приложение Б. Перечень артефактов",
        "Приложение В. Переменные окружения",
    ]
    for item in contents:
        para(document, item, size=11.5, space_after=3)

    page_break(document)

    heading(document, "1. Общие сведения о документе", 1)
    table(
        document,
        ["Параметр", "Значение"],
        [
            ["Наименование проекта", "MedInsurance — веб-система обработки страховых случаев ДМС"],
            ["Рассматриваемый период", "Спринт 1 «Фундамент», 2 недели (итерация v0.1)"],
            ["Дата формирования отчёта", REPORT_DATE],
            ["Основание", "Лабораторная работа №1 «Технологии командной разработки ПО»; "
                          "документация инициализации проекта; регламент MASTER.md"],
            ["Версия продукта", "0.1.0 (инкремент v0.1)"],
            ["Статус", "Спринт выполнен; инкремент готов к демонстрации и приёмке"],
            ["Связанные документы", "README.md, CHANGELOG.md, MASTER.md, "
                                    "MedInsurance.postman_collection.json"],
        ],
        [4.5, 12.5],
        font_size=10,
    )
    para(
        document,
        "Настоящий отчёт фиксирует фактически выполненный объём работ Спринта 1, принятые "
        "технические решения, результаты автоматических и ручных проверок, а также открытые "
        "ограничения. Отчёт подготовлен по завершении итерации и может использоваться как "
        "материал для Sprint Review и защиты лабораторной работы.",
    )

    heading(document, "2. Краткое резюме", 1)
    para(
        document,
        "Инкремент v0.1 реализован полностью: заложен технический фундамент продукта — "
        "аутентификация с JWT, ролевая модель на пять ролей, версионированная схема базы данных, "
        "справочник полисов, создание и редактирование черновика заявки пациентом, базовый "
        "интерфейс с разграничением доступа и документированный API в Swagger. Финансовый блок "
        "представлен моделями-заготовками, чтобы Спринт 3 не потребовал деструктивных миграций.",
    )
    table(
        document,
        ["Показатель", "Значение"],
        [
            ["Реализовано пользовательских историй", "8 из 8 (US 1.1–1.8)"],
            ["Эндпоинтов API", "15"],
            ["Таблиц базы данных", "9 (6 основных + 3 заготовки финансового блока)"],
            ["Автоматических тестов", "137 backend + 19 frontend, все проходят"],
            ["Покрытие кода backend", "97 % (913 инструкций, 24 непокрытых)"],
            ["Запросов в Postman-коллекции", "20 (4 папки)"],
            ["Сервисов в Docker Compose", "3 (PostgreSQL, backend, frontend/nginx)"],
            ["Проверка в Docker", "образы собраны, 3 сервиса healthy, сквозной сценарий через nginx"],
            ["Дефектов найдено и исправлено при верификации", "2"],
        ],
        [8.5, 8.5],
        font_size=10,
        center_columns=(1,),
    )
    callout(
        document,
        "Главный результат итерации",
        "Сквозной каркас «пациент → его полис → черновик заявки → история изменений» работает "
        "на реальном PostgreSQL, защищён ролевой моделью и покрыт тестами. Следующий шаг — "
        "отправка заявки и маршрутизация по ролям (Спринт 2).",
    )

    heading(document, "3. Цель и границы Спринта 1", 1)
    para(document, "Sprint Goal по документации инициализации:", bold=True, space_after=2)
    para(
        document,
        "«Заложить технический фундамент: аутентификация, ролевой доступ, схема БД, "
        "справочник полисов и черновик заявки пациента».",
        italic=True,
        space_after=8,
    )
    table(
        document,
        ["Входит в Спринт 1", "Не входит (перенесено)"],
        [
            ["Регистрация и вход, JWT, профиль пользователя",
             "Отправка заявки (DRAFT → SUBMITTED) — Спринт 2"],
            ["Пять ролей, ограничение доступа к разделам и операциям",
             "Очередь оператора и проверка полиса — Спринт 2"],
            ["Схема БД, миграции Alembic, Docker Compose",
             "Медицинская экспертиза и заключение — Спринт 2"],
            ["Справочник полисов: CRUD, лимиты, soft delete",
             "Загрузка и скачивание документов — Спринт 2"],
            ["Черновик заявки, автогенерация номера, история изменений",
             "Уведомления — Спринт 2"],
            ["Базовый интерфейс, разграничение разделов по роли",
             "Финанализ, оплата, реестры, экспорт Excel — Спринт 3"],
            ["Swagger-документация API", "Дашборд и отчётность — Спринт 3"],
        ],
        [8.5, 8.5],
        font_size=9.5,
    )

    heading(document, "4. Выполненные задачи", 1)
    heading(document, "4.1. Пользовательские истории", 2)
    table(
        document,
        ["US", "Результат", "Основные артефакты", "Проверки"],
        [
            ["1.1 Регистрация",
             "POST /auth/register: bcrypt-хеш, уникальность email без учёта регистра, политика "
             "пароля (8+ символов, буква и цифра, ≤72 байт), редирект на страницу входа",
             "routers/auth.py, services/auth_service.py, schemas/user.py, pages/RegisterPage.tsx",
             "test_auth.py"],
            ["1.2 Авторизация JWT",
             "POST /auth/login (OAuth2 password flow), токен на 60 минут, GET /auth/me, "
             "Bearer-заголовок на всех защищённых роутах, обработка 401",
             "core/security.py, api/deps.py, api/client.ts, pages/LoginPage.tsx",
             "test_auth.py"],
            ["1.3 Ролевая модель",
             "Роли patient, operator, doctor, financier, admin; зависимость require_role; "
             "скрытие разделов и защита маршрутов во фронтенде",
             "api/deps.py, auth/ProtectedRoute.tsx, auth/roles.ts",
             "test_rbac.py, test_directory.py"],
            ["1.4 Схема БД и миграции",
             "9 таблиц, ENUM как VARCHAR + CHECK, индексы и внешние ключи, мягкое удаление; "
             "миграция 0001 с сидом справочника ролей; PostgreSQL в Docker Compose",
             "models/*, alembic/versions/0001_initial_schema.py, docker-compose.yml",
             "test_constraints.py, alembic check"],
            ["1.5 Справочник полисов",
             "CRUD администратора, чтение оператором, собственные полисы пациента; пагинация, "
             "поиск, фильтры, мягкое удаление, расчёт остатка лимита",
             "routers/policies.py, services/policy_service.py, pages/PoliciesPage.tsx",
             "test_policies.py, test_directory.py"],
            ["1.6 Черновик заявки",
             "POST/GET/PATCH /claims, номер CLM-ГГГГ-NNNNNN, автор — текущий пациент, правка "
             "только своего черновика, запись CREATED/UPDATED в истории",
             "services/claim_service.py, routers/claims.py, pages/ClaimFormPage.tsx, "
             "pages/ClaimDetailPage.tsx",
             "test_claims.py, test_services.py"],
            ["1.7 Базовый интерфейс",
             "Каркас приложения, боковая навигация по роли, личный кабинет для каждой роли, "
             "формы и таблицы, адаптив под планшет",
             "layout/AppLayout.tsx, pages/DashboardPage.tsx, styles/global.css",
             "tsc --noEmit, vite build, ручной сценарий"],
            ["1.8 Swagger-документация",
             "Метаданные и описание предметной области, теги на русском языке, схема "
             "OAuth2 Password Bearer, коды ошибок, таблица доступов по ролям",
             "app/main.py",
             "test_health.py"],
        ],
        [2.6, 6.6, 5.6, 2.2],
        font_size=8.5,
    )

    heading(document, "4.2. Инфраструктурные задачи", 2)
    table(
        document,
        ["Задача", "Результат"],
        [
            ["Контейнеризация", "docker-compose.yml: PostgreSQL 16, backend (миграции при старте), "
                                "frontend (nginx, проксирование API); healthchecks"],
            ["Демонстрационные данные", "scripts/seed_demo.py: 5 учётных записей, медицинская "
                                         "организация, 2 полиса, черновик заявки; идемпотентен, "
                                         "поддерживает --reset"],
            ["Документация API для команды", "MedInsurance.postman_collection.json: 20 запросов, "
                                             "автосохранение JWT и идентификаторов"],
            ["Инженерная документация", "README.md (запуск, матрица ролей, демо-доступы), "
                                        "CHANGELOG.md (v0.1.0), карта репозитория в MASTER.md"],
            ["Контроль качества", "137 автотестов, покрытие 97 %, проверка миграций на SQLite и "
                                  "PostgreSQL, сквозной прогон стека в Docker"],
        ],
        [4.5, 12.5],
        font_size=10,
    )

    heading(document, "5. Архитектура и технологический стек", 1)
    para(
        document,
        "Backend построен по слоям: маршруты (routers) принимают HTTP-запрос и валидируют данные "
        "схемами Pydantic, бизнес-логика сосредоточена в сервисах, доступ к данным — через "
        "SQLAlchemy-модели. Такое разделение соответствует нефункциональному требованию "
        "сопровождаемости и упрощает тестирование: сервисы можно проверять без HTTP-слоя.",
    )
    bullets(
        document,
        [
            "routers — только транспорт: параметры, коды ответов, зависимости доступа;",
            "services — доменные правила: уникальность email, проверка владельца полиса, "
            "нумерация заявок, запись истории;",
            "models + db.base — схема данных, ENUM и CHECK-ограничения, мягкое удаление;",
            "schemas — контракт API, отражённый в Swagger;",
            "core — конфигурация, безопасность (bcrypt, JWT), кастомные исключения и их обработчики;",
            "frontend — слой api (axios), слой auth (контекст и guard'ы), layout и страницы.",
        ],
    )
    table(
        document,
        ["Слой", "Технология", "Назначение"],
        [
            ["Клиент", "React 18, TypeScript, Vite 6, React Router 6, axios",
             "SPA с разграничением разделов по роли, адаптивная вёрстка"],
            ["API", "FastAPI, Pydantic v2, Uvicorn",
             "REST, валидация, автогенерация OpenAPI"],
            ["Бизнес-логика", "Сервисы Python с типизацией и Google docstrings",
             "Доменные правила и транзакции"],
            ["Данные", "SQLAlchemy 2.0, Alembic, PostgreSQL 16",
             "ORM, версионирование схемы, транзакции"],
            ["Безопасность", "bcrypt (Passlib), PyJWT (HS256), RBAC",
             "Хеширование паролей, токены, разграничение доступа"],
            ["Инфраструктура", "Docker Compose, nginx",
             "Воспроизводимый запуск, раздача SPA и проксирование API"],
            ["Тестирование", "pytest, httpx/TestClient, SQLite",
             "Быстрые изолированные тесты без внешней СУБД"],
        ],
        [3.2, 6.4, 7.4],
        font_size=9.5,
    )
    heading(document, "5.1. Принятые технические решения", 2)
    table(
        document,
        ["Решение", "Обоснование"],
        [
            ["ENUM хранится как VARCHAR + CHECK, без нативных типов PostgreSQL",
             "Одна и та же миграция применяется к PostgreSQL и к SQLite, который используется "
             "в тестах; база при этом по-прежнему отвергает недопустимые значения"],
            ["Тесты выполняются на SQLite, приёмка — на PostgreSQL",
             "Тесты не требуют Docker и работают за секунды; критичные для PostgreSQL места "
             "(длины VARCHAR, регистронезависимый поиск) проверяются отдельным прогоном"],
            ["Синхронный SQLAlchemy вместо async",
             "Объём MVP не требует async; синхронные сессии проще, меньше риск ошибок "
             "в транзакциях и тестах"],
            ["Плоская раскладка node_modules (pnpm nodeLinker: hoisted)",
             "Устраняет класс ошибок «module not found» при неразрешимых junction-ссылках "
             "на Windows и в ограниченных средах сборки"],
            ["Заготовки финансового блока созданы в Спринте 1",
             "Прямая мера снижения риска «перегрузка Спринта 3 финансами» из перечня "
             "проектных рисков"],
            ["Самостоятельная регистрация только для роли patient",
             "Снижает риск повышения привилегий; служебные роли создаёт администратор или "
             "seed-скрипт, флаг ALLOW_PUBLIC_ROLE_SELECTION оставлен для демонстрации"],
        ],
        [7.0, 10.0],
        font_size=9.5,
    )

    heading(document, "6. Модель данных", 1)
    para(
        document,
        "Схема создана миграцией 0001_initial_schema, которая применяется командой "
        "alembic upgrade head и откатывается до пустой базы. Все внешние ключи имеют явное "
        "поведение при удалении, уникальные бизнес-ключи (email, номер полиса, номер заявки) "
        "защищены индексами.",
    )
    table(
        document,
        ["Таблица", "Назначение", "Ключевые поля и связи"],
        [
            ["roles", "Справочник пяти ролей", "code (уникальный), title, description"],
            ["users", "Учётные записи", "email (уникальный), full_name, hashed_password, role, "
                                       "is_active; 1:N policies, claims"],
            ["policies", "Полисы ДМС", "number (уникальный), patient_id → users, program_name, "
                                       "valid_from/valid_to, coverage_limit, used_amount, status, "
                                       "deleted_at"],
            ["claims", "Заявки на услуги", "number (уникальный), author_id → users, policy_id, "
                                           "medical_organization_id, service_description, diagnosis, "
                                           "requested_amount, payment_type, status, submitted_at"],
            ["claim_status_history", "Аудит изменений", "claim_id, user_id, from_status, to_status, "
                                                        "action, comment, created_at"],
            ["claim_files", "Документы заявки", "claim_id, original_name, stored_path, content_type, "
                                                "size_bytes, uploaded_by_id"],
            ["medical_organizations", "Заготовка: медорганизации", "name, inn (уникальный), address, "
                                                                  "contact_email, is_active"],
            ["payments", "Заготовка: оплаты", "claim_id, registry_id, payment_type, amount, status, "
                                              "paid_at"],
            ["payment_registry", "Заготовка: реестры", "number (уникальный), "
                                                       "medical_organization_id, period_start/end, "
                                                       "payment_type, status, total_amount"],
        ],
        [3.3, 5.2, 8.5],
        font_size=8.8,
    )
    heading(document, "6.1. Статусная модель заявки", 2)
    table(
        document,
        ["Статус", "Смысл", "Появляется"],
        [
            ["DRAFT", "Черновик: автор заполняет и правит данные", "Спринт 1"],
            ["SUBMITTED", "Отправлена пациентом, ожидает оператора", "Спринт 2"],
            ["POLICY_CHECK_OK", "Полис подтверждён, ожидает врача-эксперта", "Спринт 2"],
            ["MEDICAL_REVIEW", "На медицинской экспертизе", "Спринт 2"],
            ["APPROVED", "Одобрена врачом-экспертом", "Спринт 2"],
            ["REJECTED", "Отклонена с обязательной причиной", "Спринт 2"],
            ["FINANCE_REVIEW", "Финансовый анализ", "Спринт 3"],
            ["PAID", "Оплачена медицинской организации", "Спринт 3"],
        ],
        [4.0, 9.5, 3.5],
        font_size=9.5,
    )
    para(
        document,
        "Статусы объявлены в Спринте 1 полностью, чтобы переходы и CHECK-ограничения не менялись "
        "при добавлении функциональности. Финансовые поля заявки (payment_type, "
        "requested_amount) созданы, но недоступны для изменения через API — их обработка "
        "относится к Спринту 3.",
    )

    heading(document, "7. Программный интерфейс (API)", 1)
    para(
        document,
        "Аутентификация выполнена по схеме OAuth2 Password Flow: клиент отправляет email и пароль "
        "формой на /auth/login, получает подписанный JWT и передаёт его в заголовке "
        "Authorization: Bearer. Токен содержит идентификатор пользователя, роль и срок действия "
        "(60 минут). Все защищённые операции проверяют и подпись, и актуальность пользователя и "
        "его роли в базе.",
    )
    code(
        document,
        "POST /auth/login\n"
        "Content-Type: application/x-www-form-urlencoded\n"
        "username=admin@medinsurance.ru&password=Passw0rd!\n\n"
        "200 OK\n"
        '{"access_token": "eyJhbGciOi...", "token_type": "bearer", "expires_in": 3600,\n'
        ' "user": {"id": 1, "email": "admin@medinsurance.ru", "role": "admin", ...}}',
    )
    table(
        document,
        ["Метод", "Путь", "Роли", "Назначение"],
        [
            ["GET", "/health", "—", "Проверка доступности и версии"],
            ["POST", "/auth/register", "—", "Регистрация пациента"],
            ["POST", "/auth/login", "—", "Получение JWT"],
            ["GET", "/auth/me", "любая", "Профиль текущего пользователя"],
            ["GET", "/auth/users", "admin", "Справочник пользователей"],
            ["GET", "/policies", "admin, operator", "Список полисов: пагинация, поиск, фильтры"],
            ["POST", "/policies", "admin", "Создание полиса"],
            ["GET", "/policies/{id}", "admin, operator", "Полис по идентификатору"],
            ["PATCH", "/policies/{id}", "admin", "Частичное обновление"],
            ["DELETE", "/policies/{id}", "admin", "Мягкое удаление"],
            ["GET", "/policies/mine", "patient", "Полисы текущего пациента"],
            ["POST", "/claims", "patient", "Создание черновика заявки"],
            ["GET", "/claims", "любая", "Заявки пользователя с пагинацией"],
            ["GET", "/claims/{id}", "автор, staff", "Карточка с полисом и историей"],
            ["PATCH", "/claims/{id}", "автор", "Правка черновика"],
        ],
        [1.7, 4.3, 4.0, 7.0],
        font_size=9.2,
    )
    heading(document, "7.1. Ошибки и их коды", 2)
    para(
        document,
        "Все ошибки возвращаются в едином формате {\"detail\", \"code\", \"details\"}. Код code "
        "стабилен и предназначен для обработки на клиенте, detail — для показа пользователю.",
    )
    table(
        document,
        ["HTTP", "code", "Когда возникает"],
        [
            ["401", "invalid_token", "Токен отсутствует, повреждён или истёк"],
            ["401", "invalid_credentials", "Неверный email или пароль"],
            ["403", "permission_denied", "Недостаточно прав / чужой объект / отключённая учётная запись"],
            ["403", "role_selection_forbidden", "Попытка самостоятельной регистрации служебной роли"],
            ["404", "not_found", "Полис, заявка, пациент или организация не найдены"],
            ["409", "email_already_exists", "Email уже зарегистрирован"],
            ["409", "policy_number_exists", "Номер полиса уже используется"],
            ["409", "claim_locked", "Попытка изменить заявку, которая уже не черновик"],
            ["422", "invalid_patient", "Полис привязывается к пользователю без роли patient"],
            ["422", "invalid_policy_period", "Дата окончания полиса раньше даты начала"],
            ["422", "validation_error (Pydantic)", "Нарушение схемы запроса"],
        ],
        [1.8, 5.2, 10.0],
        font_size=9.2,
    )

    heading(document, "8. Ролевая модель и пользовательский интерфейс", 1)
    table(
        document,
        ["Роль", "Стартовая страница", "Доступно в v0.1"],
        [
            ["patient", "/claims", "Свои полисы, создание и правка черновиков, список заявок, "
                                   "карточка с историей"],
            ["operator", "/dashboard", "Просмотр справочника полисов, карточка любой заявки"],
            ["doctor", "/dashboard", "Карточка любой заявки с историей (без очереди — Спринт 2)"],
            ["financier", "/dashboard", "Карточка заявки без финансовых операций (Спринт 3)"],
            ["admin", "/policies", "Полный CRUD полисов, справочник пациентов для привязки полиса"],
        ],
        [2.6, 3.2, 11.2],
        font_size=9.5,
    )
    para(
        document,
        "Интерфейс построен как SPA: боковая навигация формируется по роли, недоступные разделы "
        "не отображаются, а прямой переход на закрытый маршрут показывает страницу 403. "
        "Реализованы экраны: вход, регистрация, рабочий стол роли, справочник полисов с модальной "
        "формой, список заявок, форма черновика, карточка заявки с таймлайном истории, страница "
        "404. Вёрстка адаптируется: при ширине до 1024 px навигация становится верхней панелью, "
        "таблицы прокручиваются горизонтально, карточки перестраиваются в одну колонку.",
    )

    heading(document, "9. Тестирование и результаты проверок", 1)
    heading(document, "9.1. Автоматические тесты backend", 2)
    para(
        document,
        "Тесты изолированы: для каждой проверки создаётся отдельная база SQLite со полной схемой, "
        "подменяется зависимость сессии, JWT выпускаются реальной функцией. Проверяются успешные "
        "сценарии, граничные значения и ошибочные данные — в соответствии с разделом 4 MASTER.md.",
    )
    table(
        document,
        ["Файл", "Тестов", "Что проверяет"],
        [
            ["test_auth.py", "28", "Регистрация, политика пароля, дубликаты email, вход, "
                                   "JWT (в т.ч. просроченный и повреждённый), профиль, отключённый аккаунт"],
            ["test_claims.py", "29", "Черновики, номер, автор, чужой полис, правка, блокировка "
                                     "не-черновика, история, видимость для staff"],
            ["test_policies.py", "19", "CRUD, пагинация, поиск, фильтры, период, дубликат номера, "
                                       "мягкое удаление, сохранение неизменённых полей"],
            ["test_rbac.py", "19", "Матрица доступа по пяти ролям, require_role, анонимный доступ"],
            ["test_services.py", "19", "Границы действия полиса, остаток лимита, формат номера, "
                                       "матрица видимости заявки"],
            ["test_health.py", "8", "Health, OpenAPI, схема Bearer, теги, Swagger UI"],
            ["test_directory.py", "7", "Собственные полисы пациента, справочник пользователей admin"],
            ["test_constraints.py", "4", "CHECK статусов и периода, уникальность номера на уровне БД"],
            ["test_config.py", "4", "Разбор CORS_ORIGINS и DATABASE_URL из переменных окружения "
                                    "(регрессия запуска в Docker)"],
            ["Итого", "137", "Все проходят"],
        ],
        [4.0, 1.8, 11.2],
        font_size=9.2,
        center_columns=(1,),
    )
    heading(document, "9.2. Покрытие кода", 2)
    table(
        document,
        ["Группа модулей", "Покрытие"],
        [
            ["api/routers (все маршруты)", "100 %"],
            ["services (auth, policies, claims)", "92–100 %"],
            ["models, schemas", "92–100 %"],
            ["core (config, security, exceptions)", "93–100 %"],
            ["db/session", "62 % (не задействованы ветки создания движка)"],
            ["Итого по backend", "97 %"],
        ],
        [10.0, 7.0],
        font_size=9.5,
    )
    heading(document, "9.3. Прогоны и приёмка", 2)
    table(
        document,
        ["Проверка", "Команда", "Результат"],
        [
            ["Модульные и интеграционные тесты",
             "pytest -q (backend)",
             "137 passed, 1 предупреждение сторонней библиотеки"],
            ["Покрытие",
             "pytest --cov=app",
             "97 % (913 инструкций, 24 непокрытых)"],
            ["Типы фронтенда",
             "tsc --noEmit (frontend)",
             "0 ошибок"],
            ["Production-сборка",
             "vite build",
             "Разделение на чанки: основной JS ≈ 241 кБ (gzip 81 кБ), CSS 12,6 кБ"],
            ["Тесты фронтенда",
             "vitest run",
             "19 passed (разбор ошибок API, guard ролей, валидация формы)"],
            ["Линтеры фронтенда",
             "eslint . · prettier --check",
             "0 ошибок (одно предупреждение fast-refresh), форматирование единообразно"],
            ["Миграции, SQLite",
             "alembic upgrade head → downgrade base → upgrade head → check",
             "Без ошибок, «No new upgrade operations detected»"],
            ["Миграции и API, PostgreSQL 16.1",
             "upgrade head + seed_demo + 15 проверок сценария",
             "15 из 15 успешно, дрейфа схемы нет"],
            ["Docker Compose",
             "docker compose up --build -d; seed_demo; проверки через nginx",
             "Образы собраны, 3 сервиса healthy, сквозной сценарий успешен"],
            ["Живой smoke-тест API",
             "uvicorn + 10 REST-проверок (health, логины, полисы, заявки, 403)",
             "Все проверки успешны"],
        ],
        [4.2, 6.6, 6.2],
        font_size=8.8,
    )
    para(
        document,
        "Автоматизированных тестов фронтенда в объёме Спринта 1 нет: проверялись статическая "
        "типизация, production-сборка и ручной сценарий (Приложение А). Это осознанное ограничение "
        "итерации; при необходимости в Спринте 2 добавляется Vitest и Playwright.",
        size=11,
        italic=True,
    )

    heading(document, "10. Дефекты, обнаруженные при верификации", 1)
    para(
        document,
        "Пять дефектов выявлены не тестами на SQLite, а на реальном PostgreSQL и при первом "
        "запуске стека в Docker. Все исправлены до сдачи инкремента, каждый подтверждён "
        "повторной проверкой.",
    )
    table(
        document,
        ["№", "Дефект", "Причина", "Исправление и проверка"],
        [
            ["1", "Создание заявки падало на PostgreSQL: «значение не умещается в тип "
                  "character varying(32)»",
             "Временный номер заявки формировался как TMP- + 32 hex-символа (36 знаков) при "
             "ширине колонки 32; SQLite длину строки не контролирует",
             "Временный префикс укорочен до 20 hex-символов; повторно выполнены 137 тестов и "
             "15 проверок на PostgreSQL"],
            ["2", "Поиск по-русски без учёта регистра не работал в тестах",
             "Встроенная функция lower() в SQLite меняет регистр только латиницы, тогда как "
             "PostgreSQL корректно обрабатывает кириллицу",
             "В тестовую БД зарегистрирована Unicode-версия lower(); поведение тестов теперь "
             "совпадает с продуктивной СУБД"],
            ["3", "Backend в контейнере уходил в цикл перезапуска",
             "CORS_ORIGINS задаётся строкой через запятую, а pydantic-settings пытался "
             "разобрать значение как JSON ещё до валидатора",
             "Для поля включён NoDecode; добавлены 4 регрессионных теста (test_config.py), "
             "полный набор — 137"],
            ["4", "Сборка образа frontend падала с ERR_PNPM_IGNORED_BUILDS (exit 1)",
             "pnpm-workspace.yaml и .npmrc копировались в образ после pnpm install, поэтому "
             "настройка strictDepBuilds не применялась; pnpm-скрипт typecheck ссылался на "
             "несуществующий tsconfig.app.json",
             "Конфигурация pnpm копируется до установки; build = tsc --noEmit && vite build; "
             "образ собирается, контейнер healthy"],
            ["5", "Контекст сборки frontend — 143 МБ, в образ попадали Windows node_modules",
             "Отсутствовал .dockerignore, а COPY . . перезаписывал Linux-зависимости хостовыми",
             "Добавлены .dockerignore для frontend и backend; сборка чистая, контейнер healthy"],
        ],
        [0.8, 5.2, 5.5, 5.5],
        font_size=8.8,
    )

    heading(document, "11. Ограничения и известные проблемы", 1)
    table(
        document,
        ["Ограничение", "Причина", "Влияние и план"],
        [
            ["Нет CI-пайплайна",
             "Задачи CI не входили в Спринт 1",
             "Все проверки выполняются локально; GitHub Actions — кандидат в бэклог"],
            ["Нет линтера в пайплайне",
             "ruff/flake8 не включены в зависимости",
             "Код соответствует PEP 8 и типизирован; предлагается добавить ruff как задачу "
             "Спринта 2"],
            ["Очереди заявок и проверка полиса отсутствуют",
             "Относятся к Спринту 2 по плану",
             "Оператор и врач открывают карточку заявки по ссылке; списки появятся в Спринте 2"],
            ["Нет refresh-токена и блокировки перебора паролей",
             "Требования Спринта 1 не предусматривали",
             "Токен живёт 60 минут; rate limiting — кандидат в бэклог"],
            ["Автотестов фронтенда нет",
             "Объём итерации",
             "Проверены tsc, сборка и ручной сценарий; Vitest/Playwright — в Спринте 2"],
            ["Файлы заявки хранятся локально (будет реализовано в Спринте 2)",
             "Ограничение учебного проекта",
             "Абстракция хранилища позволит перейти на S3/MinIO без изменения API"],
        ],
        [4.6, 4.8, 7.6],
        font_size=8.8,
    )

    heading(document, "12. Запуск, демонстрационные данные и проверка", 1)
    heading(document, "12.1. Запуск через Docker Compose", 2)
    code(
        document,
        "cp .env.example .env\n"
        "docker compose up --build -d\n"
        "docker compose exec backend python -m scripts.seed_demo\n\n"
        "SPA:      http://localhost:8080\n"
        "API:      http://localhost:8000\n"
        "Swagger:  http://localhost:8000/docs\n"
        "PostgreSQL: localhost:5433 (dms / dms)\n\n"
        "# Демо-учётки на странице входа в Docker скрыты по умолчанию.\n"
        "# Показать: VITE_SHOW_DEMO_CREDENTIALS=true docker compose build frontend",
    )
    heading(document, "12.2. Локальный запуск без Docker", 2)
    code(
        document,
        "cd backend\n"
        "python -m venv .venv && .venv\\Scripts\\activate\n"
        "pip install -r requirements-dev.txt\n"
        "copy .env.example .env\n"
        "alembic upgrade head\n"
        "python -m scripts.seed_demo\n"
        "uvicorn app.main:app --reload --port 8000\n\n"
        "cd frontend && pnpm install && pnpm dev    # http://localhost:5173",
    )
    heading(document, "12.3. Демонстрационные учётные записи", 2)
    table(
        document,
        ["Email", "Роль", "Что показать"],
        [
            ["patient@medinsurance.ru", "patient", "Свои полисы, создание и правка черновика, история"],
            ["operator@medinsurance.ru", "operator", "Справочник полисов только для чтения"],
            ["doctor@medinsurance.ru", "doctor", "Карточка заявки пациента"],
            ["financier@medinsurance.ru", "financier", "Роль присутствует, финансовые действия — Спринт 3"],
            ["admin@medinsurance.ru", "admin", "CRUD полисов, справочник пациентов"],
        ],
        [5.4, 2.4, 9.2],
        font_size=9.2,
    )
    para(document, "Пароль для всех демонстрационных записей: Passw0rd!.", size=10, italic=True)

    heading(document, "13. Соответствие Definition of Done и регламенту MASTER.md", 1)
    table(
        document,
        ["Требование", "Состояние", "Подтверждение"],
        [
            ["Код написан и работает", "Выполнено", "Запуск API, smoke-тест, production-сборка SPA"],
            ["Пройден code review", "Выполнено (внутренняя проверка одним исполнителем)",
             "Самопроверка по чек-листу MASTER.md; в командном процессе — ревью PR"],
            ["Покрыт тестами", "Выполнено", "137 тестов, покрытие 97 %"],
            ["API-контракт отражён в Swagger", "Выполнено", "GET /openapi.json, тесты OpenAPI"],
            ["Нет критических багов", "Выполнено", "Найденные дефекты исправлены, повторно проверены"],
            ["Задача продемонстрирована", "Готово к демонстрации", "Сценарий в Приложении А"],
            ["Обновлён CHANGELOG.md", "Выполнено", "Версия 0.1.0, разделы Added/Changed/Fixed/Security"],
            ["Обновлена карта репозитория", "Выполнено", "Раздел 2 MASTER.md"],
            ["Обновлена Postman-коллекция", "Выполнено", "20 запросов, автосохранение JWT"],
            ["Unit-тесты на новые функции", "Выполнено", "tests/, pytest"],
        ],
        [5.4, 5.0, 6.6],
        font_size=9.0,
    )

    heading(document, "14. Итоги и следующий шаг", 1)
    bullets(
        document,
        [
            "Инкремент v0.1 закрывает все восемь пользовательских историй Спринта 1 и формирует "
            "работающий фундамент продукта.",
            "Система проверена на двух СУБД, миграции обратимы, схема не имеет дрейфа; "
            "production-сборка фронтенда собирается, стек из трёх контейнеров проходит "
            "сквозной сценарий через nginx.",
            "Ролевая модель и история изменений заявки заложены с запасом под Спринт 2, "
            "финансовые модели — под Спринт 3.",
            "Найденные при верификации дефекты исправлены; открытые ограничения зафиксированы "
            "в разделе 11 и не блокируют приёмку.",
        ],
    )
    callout(
        document,
        "Предложение к Спринту 2",
        "Реализовать переход DRAFT → SUBMITTED, очередь оператора с проверкой полиса, очередь "
        "врача-эксперта и медицинское заключение, загрузку документов и уведомления. Перед "
        "началом работ состав задач и критерии приёмки согласуются с Product Owner.",
        fill="FFF4E5",
    )

    heading(document, "Приложение А. Краткий сценарий ручной проверки", 1)
    para(
        document,
        "Полный пошаговый сценарий (73 проверки) вынесен в отдельный документ "
        f"«{SCENARIO_FILE_NAME}». Ниже — минимальный набор из десяти " 
        "проверок для демонстрации на Sprint Review.",
    )
    table(
        document,
        ["№", "Действие", "Ожидаемый результат"],
        [
            ["1", "Запустить стек и выполнить seed_demo", "SPA открывается, API отвечает, "
                                                          "в системе 5 пользователей, 2 полиса, 1 черновик"],
            ["2", "Войти как admin", "Открывается справочник полисов, доступны создание и удаление"],
            ["3", "Создать полис с датой окончания раньше начала", "Сообщение об ошибке, полис не создан"],
            ["4", "Создать корректный полис", "Полис в таблице, остаток равен лимиту"],
            ["5", "Войти как patient", "Открываются «Мои заявки», раздела «Полисы» нет"],
            ["6", "Создать черновик с услугой и суммой", "Номер формата CLM-ГГГГ-NNNNNN, статус «Черновик», "
                                                        "в истории запись «Создание»"],
            ["7", "Изменить черновик", "Данные сохранены, в истории новая запись «Изменение»"],
            ["8", "Открыть /policies под пациентом", "Страница 403, доступ запрещён"],
            ["9", "Войти как doctor и открыть заявку пациента", "Карточка с полисом и историей, "
                                                                 "кнопки редактирования нет"],
            ["10", "Открыть /docs, авторизоваться", "Swagger содержит все 15 операций и схему Bearer"],
        ],
        [0.8, 7.2, 9.0],
        font_size=8.8,
        center_columns=(0,),
    )

    heading(document, "Приложение Б. Перечень артефактов", 1)
    table(
        document,
        ["Артефакт", "Назначение"],
        [
            ["backend/app/", "Реализация API: ядро, модели, схемы, сервисы, маршруты"],
            ["backend/alembic/versions/0001_initial_schema.py", "Миграция схемы БД Спринта 1"],
            ["backend/scripts/seed_demo.py", "Демонстрационные данные"],
            ["backend/tests/", "137 автотестов"],
            ["frontend/src/**/__tests__/", "19 автотестов (Vitest + Testing Library)"],
            ["frontend/src/", "SPA: страницы, маршрутизация, работа с API, стили"],
            ["docker-compose.yml, backend/Dockerfile, frontend/Dockerfile, frontend/nginx.conf",
             "Запуск и развёртывание"],
            ["MedInsurance.postman_collection.json", "Коллекция запросов API"],
            ["README.md", "Инструкции по запуску, матрица ролей, демо-доступы"],
            ["CHANGELOG.md", "История изменений версии 0.1.0"],
            ["MASTER.md", "Регламент работы и актуальная карта репозитория"],
            ["docs/" + REPORT_FILE_NAME, "Настоящий отчёт"],
            ["docs/" + SCENARIO_FILE_NAME, "Сценарий ручной проверки"],
            ["docs/Документация_Backend_17-10-2026.docx",
             "Подробная документация backend: API, модель данных, эксплуатация"],
            ["docs/Документация_Frontend_17-10-2026.docx",
             "Подробная документация frontend: архитектура SPA, экраны, UI-kit"],
        ],
        [7.6, 9.4],
        font_size=9.2,
    )

    heading(document, "Приложение В. Переменные окружения", 1)
    table(
        document,
        ["Переменная", "По умолчанию", "Назначение"],
        [
            ["DATABASE_URL", "postgresql+psycopg://dms:dms@localhost:5432/dms", "Подключение к БД"],
            ["JWT_SECRET_KEY", "dev-значение", "Подпись токенов (менять в эксплуатации)"],
            ["JWT_ALGORITHM", "HS256", "Алгоритм подписи"],
            ["ACCESS_TOKEN_EXPIRE_MINUTES", "60", "Время жизни токена"],
            ["CORS_ORIGINS", "localhost:5173, localhost:8080", "Разрешённые origin SPA"],
            ["ALLOW_PUBLIC_ROLE_SELECTION", "false", "Выбор роли при регистрации (демо)"],
            ["SQL_ECHO", "false", "Вывод SQL-запросов"],
            ["VITE_API_BASE_URL", "http://localhost:8000", "Базовый URL API для SPA"],
        ],
        [6.6, 4.8, 5.6],
        font_size=9.0,
    )

    output_path = DOCS_DIR / REPORT_FILE_NAME
    document.save(output_path)
    return output_path


# --------------------------------------------------------------------------- scenario


def build_scenario() -> Path:
    """Собрать сценарий ручного тестирования."""
    document = setup_document(
        "Сценарий ручного тестирования Спринта 1 — MedInsurance v0.1",
        "Чек-лист приёмочной проверки инкремента v0.1",
    )
    _running_header(
        document.sections[0],
        "MedInsurance · Сценарий тестирования · Спринт 1 · " + REPORT_DATE,
    )
    _page_number_footer(document.sections[0], "— ")

    para(document, "MedInsurance — система ДМС", size=11, color=MUTED, space_after=2)
    para(document, "Сценарий ручного тестирования Спринта 1", size=22, bold=True,
         color=INK, space_after=4)
    para(
        document,
        "Инкремент v0.1: аутентификация, RBAC, справочник полисов, черновик заявки, интерфейс",
        size=11.5,
        italic=True,
        color=MUTED,
        space_after=10,
    )
    table(
        document,
        ["Параметр", "Значение"],
        [
            ["Документ", "MED-INS-S1-TC-1.0"],
            ["Дата", REPORT_DATE],
            ["Проверяемая версия", "0.1.0 (инкремент v0.1)"],
            ["Окружение", "Docker Compose или локальный запуск (backend + frontend)"],
            ["Ориентировочное время", "40–60 минут"],
            ["Проверок", "73"],
        ],
        [4.5, 12.5],
        font_size=10,
    )

    heading(document, "1. Подготовка окружения", 1)
    heading(document, "1.1. Вариант А: Docker Compose (рекомендуется)", 2)
    code(
        document,
        "cp .env.example .env\n"
        "docker compose up --build -d\n"
        "docker compose exec backend python -m scripts.seed_demo\n"
        "docker compose ps                 # все сервисы должны быть healthy",
    )
    heading(document, "1.2. Вариант Б: локальный запуск", 2)
    code(
        document,
        "cd backend && alembic upgrade head && python -m scripts.seed_demo\n"
        "uvicorn app.main:app --reload --port 8000\n"
        "cd frontend && pnpm dev           # http://localhost:5173",
    )
    heading(document, "1.3. Тестовые данные", 2)
    table(
        document,
        ["Email", "Пароль", "Роль"],
        [
            ["patient@medinsurance.ru", "Passw0rd!", "patient"],
            ["operator@medinsurance.ru", "Passw0rd!", "operator"],
            ["doctor@medinsurance.ru", "Passw0rd!", "doctor"],
            ["financier@medinsurance.ru", "Passw0rd!", "financier"],
            ["admin@medinsurance.ru", "Passw0rd!", "admin"],
        ],
        [6.5, 5.0, 5.5],
        font_size=9.8,
    )
    para(
        document,
        "В production-сборке (Docker) блок демо-учёток на странице входа скрыт — используйте "
        "данные из таблицы выше. В dev-режиме блок отображается на странице входа.",
        size=10,
        italic=True,
        color=MUTED,
    )
    callout(
        document,
        "Правила фиксации результатов",
        "В колонке «Отметка» ставьте «+», если результат совпал с ожидаемым, «–», если не совпал, "
        "и «!», если проверка неприменима. Для каждой «–» приложите шаги воспроизведения, "
        "фактический результат, скриншот и фрагмент лога (см. раздел 8).",
    )

    heading(document, "2. Доступность системы", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["A-01", "Открыть http://localhost:8000/health",
             "Ответ 200: {\"status\":\"ok\",\"version\":\"0.1.0\",\"environment\":\"...\"}", ""],
            ["A-02", "Открыть http://localhost:8080 (или :5173)",
             "Загружается страница входа с логотипом MedInsurance, без ошибок в консоли", ""],
            ["A-03", "Открыть http://localhost:8000/docs",
             "Swagger UI, 15 операций, теги «Сервис», «Аутентификация», «Полисы», «Заявки»", ""],
            ["A-04", "Проверить compose ps (вариант А)",
             "Три сервиса запущены, backend и db — healthy", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "3. Регистрация и вход", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["B-01", "Страница входа → «Зарегистрироваться как пациент». Заполнить ФИО, новый email, "
                     "пароль Passw0rd!, подтверждение. Отправить",
             "Сообщение об успешной регистрации, переход на страницу входа, email подставлен", ""],
            ["B-02", "Повторить регистрацию с тем же email, но в другом регистре (PATIENT@…)",
             "Ошибка 409 «Пользователь с таким email уже существует»", ""],
            ["B-03", "Регистрация с паролем «Pa1»",
             "Ошибка валидации: минимум 8 символов; пользователь не создан", ""],
            ["B-04", "Регистрация с паролем без цифр (PasswordOnly)",
             "Ошибка валидации: пароль должен содержать цифру", ""],
            ["B-05", "Регистрация с email «not-an-email»",
             "Ошибка валидации email", ""],
            ["B-06", "Регистрация с ФИО из пробелов",
             "Ошибка валидации: ФИО минимум 2 символа", ""],
            ["B-07", "Через API (Postman/Swagger) отправить регистрацию с role=admin",
             "403, код role_selection_forbidden (при ALLOW_PUBLIC_ROLE_SELECTION=false)", ""],
            ["B-08", "Войти с email patient@medinsurance.ru и паролем Passw0rd!",
             "Успешный вход, в шапке роль «Пациент», открываются «Мои заявки»", ""],
            ["B-09", "Выйти и войти с неверным паролем",
             "Сообщение «Неверный email или пароль», токен не сохраняется", ""],
            ["B-10", "Войти с несуществующим email",
             "Тот же ответ 401 (без раскрытия факта отсутствия пользователя)", ""],
            ["B-11", "Обновить страницу клавишей F5 после входа",
             "Сессия сохраняется, пользователь остаётся в системе", ""],
            ["B-12", "Выйти, затем открыть /claims напрямую",
             "Переадресация на страницу входа", ""],
            ["B-13", "Изменить сохранённый токен в sessionStorage на произвольный, обновить страницу",
             "Сессия сбрасывается, переадресация на вход", ""],
            ["B-14", "Открыть страницу входа в Docker-сборке (production)",
             "Блок «Демонстрационные учётные записи» отсутствует; в dev-режиме он виден", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "4. Ролевая модель", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["C-01", "Войти как patient: осмотреть боковое меню",
             "Пункты «Рабочий стол», «Заявки», «Новый черновик»; пункта «Полисы» нет", ""],
            ["C-02", "Пациент открывает /policies вручную",
             "Страница 403 «Доступ запрещён», указана допустимая роль", ""],
            ["C-03", "Войти как admin: открыть «Полисы»",
             "Таблица полисов, кнопки «Новый полис», «Изменить», «Удалить»", ""],
            ["C-04", "Войти как operator: открыть «Полисы»",
             "Таблица доступна, кнопок создания/изменения/удаления нет, есть фильтр «Показать удалённые»?", ""],
            ["C-05", "Войти как doctor: открыть /policies",
             "403; при этом карточка заявки пациента по прямой ссылке открывается", ""],
            ["C-06", "Войти как financier: осмотреть меню и /policies",
             "Только «Рабочий стол» и «Заявки»; /policies возвращает 403", ""],
            ["C-07", "API: patient → GET /policies",
             "403 permission_denied", ""],
            ["C-08", "API: doctor → POST /claims",
             "403 permission_denied (создавать заявки может только patient)", ""],
            ["C-09", "API без заголовка Authorization → GET /claims",
             "401 invalid_token", ""],
            ["C-10", "Войти как operator → «Заявки» → ввести CLM-2026-000001 → «Открыть заявку»",
             "Открывается карточка заявки № 1 с полисом и историей; поиск работает по ID и номеру", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "5. Справочник полисов (admin / operator)", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["D-01", "admin → «Полисы»",
             "В списке два полиса из seed: POL-DEMO-0001 (действует) и POL-DEMO-0002 (истёк); "
             "видны пациент, программа, период, лимит, остаток, статус", ""],
            ["D-02", "Поиск: POL-DEMO-0001",
             "Одна запись", ""],
            ["D-03", "Поиск: премиум",
             "Одна запись (POL-DEMO-0002, программа «ДМС «Премиум»»)", ""],
            ["D-04", "Поиск по фамилии пациента: петров",
             "Два полиса одного пациента", ""],
            ["D-05", "Фильтр статуса «Действует»",
             "Остаются только полисы со статусом ACTIVE", ""],
            ["D-06", "«Новый полис»: выбрать пациента, номер POL-TEST-1, программа, даты в пределах "
                     "года, лимит 300000",
             "Полис создан, появился в таблице, остаток = 300 000 ₽", ""],
            ["D-07", "Создание полиса с датой окончания раньше даты начала",
             "Сообщение об ошибке периода, полис не создан", ""],
            ["D-08", "Создание полиса с номером pol-test-1 (другой регистр)",
             "409, номер уже используется (номера нормализуются к верхнему регистру)", ""],
            ["D-09", "Создание полиса с отрицательным лимитом",
             "Ошибка валидации, полис не создан", ""],
            ["D-10", "Изменить лимит созданного полиса на 450000",
             "Лимит и остаток обновились, период и программа не изменились", ""],
            ["D-11", "Удалить полис POL-TEST-1 и подтвердить",
             "Строка исчезает из списка (мягкое удаление), запрос повторно — 404", ""],
            ["D-12", "Включить «Показать удалённые»",
             "Удалённый полис виден со статусом «Заблокирован»", ""],
            ["D-13", "operator: попытка создать полис через UI и API",
             "В UI кнопки нет; API возвращает 403", ""],
            ["D-14", "Ввести в поиск «пол» и быстро допечатать «POL-DEMO»",
             "Запрос уходит после паузы 300 мс; в Network виден один запрос, список начинается "
             "с первой страницы", ""],
            ["D-15", "Открыть «Новый полис» и нажать Esc; затем открыть снова и пройти Tab по полям",
             "Окно закрывается по Esc, фокус возвращается на кнопку «Новый полис», Tab не выходит "
             "за пределы диалога", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "6. Заявки (patient / staff)", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["E-01", "patient → «Мои заявки»",
             "Отображается черновик из seed CLM-…-000001 со статусом «Черновик»", ""],
            ["E-02", "«Новый черновик»: выбрать полис, услугу «Консультация кардиолога», "
                     "диагноз I10, сумму 4500",
             "Открывается карточка: номер вида CLM-2026-000002, статус «Черновик», в истории "
             "запись «Создание»", ""],
            ["E-03", "Создать черновик без полиса (оставить «Без полиса»)",
             "Черновик сохраняется, поле полиса пустое", ""],
            ["E-04", "Создать черновик с услугой из 3 символов",
             "Ошибка «Опишите услугу (минимум 5 символов)», заявка не создана", ""],
            ["E-05", "Создать черновик с отрицательной суммой",
             "Ошибка валидации суммы", ""],
            ["E-06", "Открыть созданный черновик → «Изменить черновик» → изменить диагноз и сумму",
             "Изменения сохранены; в истории появилась запись «Изменение» с временем", ""],
            ["E-07", "Открыть карточку заявки другого пациента по прямой ссылке",
             "403 «Нет доступа к этой заявке» (для пользователя без прав)", ""],
            ["E-08", "API: создать заявку с полисом другого пациента",
             "403 permission_denied", ""],
            ["E-09", "Фильтр статуса «Одобрена» в «Моих заявках»",
             "Список пуст — в v0.1 заявки не отправляются", ""],
            ["E-10", "Создать 11 заявок и проверить кнопки «Назад/Вперёд»",
             "Пагинация по 10 записей, счётчик «Всего» корректен", ""],
            ["E-11", "doctor: открыть заявку пациента",
             "Видны данные, полис, история; кнопки редактирования нет", ""],
            ["E-12", "Убедиться, что кнопки «Отправить заявку» нет",
             "Отправка относится к Спринту 2 — ограничение зафиксировано, дефектом не является", ""],
            ["E-13", "Прокрутить карточку заявки вниз",
             "Видны неактивные блоки «Документы» (Спринт 2) и «Финансовый блок» (Спринт 3) "
             "без кнопок загрузки и оплаты", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "7. Интерфейс, адаптивность и устойчивость", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["F-01", "Сузить окно до 1024 px",
             "Боковая панель становится верхней, таблицы прокручиваются горизонтально, "
             "ничего не наезжает друг на друга", ""],
            ["F-02", "Сузить окно до 768 px (планшет)",
             "Карточки в одну колонку, формы и кнопки доступны, текст читаем", ""],
            ["F-03", "Открыть «Рабочий стол» под каждой из пяти ролей",
             "Содержимое соответствует роли: доступные функции и план следующих спринтов", ""],
            ["F-04", "Остановить backend и обновить список полисов",
             "Понятное сообщение «Нет соединения с API (…). Проверьте, запущен ли backend», "
             "без белого экрана", ""],
            ["F-05", "Перейти на несуществующий адрес /unknown",
             "Страница 404 с кнопкой возврата на рабочий стол", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "8. Swagger и Postman", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["G-01", "Swagger → Authorize → логин admin@medinsurance.ru",
             "Авторизация проходит, GET /auth/me возвращает 200 и профиль admin", ""],
            ["G-02", "Выполнить GET /policies под пациентом (другой токен)",
             "403 с телом {detail, code: permission_denied}", ""],
            ["G-03", "Выполнить POST /claims без токена",
             "401 invalid_token", ""],
            ["G-04", "Проверить описание OpenAPI",
             "Есть схема OAuth2PasswordBearer с tokenUrl /auth/login, теги на русском, "
             "таблица доступов по ролям", ""],
            ["G-05", "Импортировать MedInsurance.postman_collection.json",
             "4 папки, 20 запросов; Login (admin) сохраняет access_token, Create policy — policyId, "
             "Login (patient) + Create draft — claimId", ""],
            ["G-06", "Запустить коллекцию последовательно",
             "Все запросы возвращают заявленные коды, включая негативные (401/403/409)", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "9. Нефункциональные проверки", 1)
    table(
        document,
        ["ID", "Действие", "Ожидаемый результат", "Отметка"],
        [
            ["H-01", "Проверить, что пароль не возвращается API",
             "В ответах /auth/register, /auth/login, /auth/me и /auth/users нет hashed_password", ""],
            ["H-02", "Открыть DevTools → Application → Session Storage",
             "Хранится только JWT (ключ medinsurance.access_token), пароль нигде не сохраняется", ""],
            ["H-03", "Обновить страницу на медленном соединении (Throttling: Slow 3G)",
             "Появляются индикаторы загрузки, интерфейс остаётся отзывчивым", ""],
            ["H-04", "Создать 200 заявок и открыть список",
             "Список открывается за приемлемое время, работает пагинация", ""],
            ["H-05", "Проверить, что удалённый полис не предлагается в форме заявки",
             "В списке «Мои полисы» удалённых нет", ""],
            ["H-06", "Закрыть вкладку с приложением и открыть сайт заново",
             "Сессия завершена: приложение предлагает войти (sessionStorage не переживает вкладку)", ""],
        ],
        [1.4, 6.2, 7.4, 2.0],
        font_size=9.0,
        center_columns=(0, 3),
    )

    heading(document, "10. Сводная таблица результатов", 1)
    table(
        document,
        ["Блок", "Проверок", "Выполнено «+»", "Дефектов «–»", "Комментарий"],
        [
            ["A. Доступность системы", "4", "", "", ""],
            ["B. Регистрация и вход", "14", "", "", ""],
            ["C. Ролевая модель", "10", "", "", ""],
            ["D. Справочник полисов", "15", "", "", ""],
            ["E. Заявки", "13", "", "", ""],
            ["F. Интерфейс и адаптивность", "5", "", "", ""],
            ["G. Swagger и Postman", "6", "", "", ""],
            ["H. Нефункциональные проверки", "6", "", "", ""],
            ["Итого", "73", "", "", ""],
        ],
        [5.4, 2.2, 2.6, 2.4, 4.4],
        font_size=9.2,
        center_columns=(1, 2, 3),
    )

    callout(
        document,
        "Критерий приёмки инкремента",
        "Спринт считается принятым, если все проверки блоков A–E выполнены со знаком «+», "
        "а оставшиеся замечания классифицированы как minor и не влияют на сквозной сценарий.",
    )

    heading(document, "11. Форма отчёта о дефекте", 1)
    para(
        document,
        "Для каждой не пройденной проверки заполните карточку — этого достаточно, чтобы "
        "воспроизвести и исправить проблему без дополнительных вопросов.",
    )
    table(
        document,
        ["Поле", "Значение"],
        [
            ["Идентификатор проверки", "например, D-10"],
            ["Заголовок", "краткая суть дефекта"],
            ["Шаги воспроизведения", "1) … 2) … 3) …"],
            ["Ожидаемый результат", "что должно было произойти"],
            ["Фактический результат", "что произошло на самом деле"],
            ["Окружение", "браузер и версия, ОС, вариант запуска (Docker / локально), версия 0.1.0"],
            ["Серьёзность", "blocker / critical / major / minor"],
            ["Вложения", "скриншот, фрагмент лога backend или консоли браузера"],
        ],
        [5.2, 11.8],
        font_size=9.0,
    )

    output_path = DOCS_DIR / SCENARIO_FILE_NAME
    document.save(output_path)
    return output_path


def main() -> None:
    """Собрать оба документа и напечатать пути."""
    report_path = build_report()
    scenario_path = build_scenario()
    for path in (report_path, scenario_path):
        size_kb = path.stat().st_size / 1024
        print(f"OK {path.name} ({size_kb:.1f} КБ)")


if __name__ == "__main__":
    main()
