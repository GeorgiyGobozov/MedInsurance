"""Payment registry: build from approved claims, move statuses, export to Excel."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from uuid import uuid4
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError, RegistryConflictError
from app.models.claim import Claim
from app.models.enums import ClaimStatus, PaymentStatus, RegistryStatus
from app.models.payment import Payment, PaymentRegistry
from app.models.user import MedicalOrganization, User
from app.schemas.registry import RegistryCreate


def build_registry_number(registry_id: int, created_at: datetime | None = None) -> str:
    """Build a registry number in the form ``REG-2026-000123``."""
    moment = created_at or datetime.now(timezone.utc)
    return f"REG-{moment.year}-{registry_id:06d}"


def _registry_options():
    """Eager load relationships required by ``RegistryRead``."""
    return (
        selectinload(PaymentRegistry.medical_organization),
        selectinload(PaymentRegistry.created_by),
        selectinload(PaymentRegistry.payments)
        .selectinload(Payment.claim)
        .selectinload(Claim.author),
    )


def list_registries(
    db: Session,
    *,
    page: int = 1,
    size: int = 20,
    status: RegistryStatus | None = None,
    medical_organization_id: int | None = None,
) -> tuple[list[PaymentRegistry], int]:
    """Return a page of payment registries."""
    filters = []
    if status is not None:
        filters.append(PaymentRegistry.status == status)
    if medical_organization_id is not None:
        filters.append(PaymentRegistry.medical_organization_id == medical_organization_id)

    total = db.scalar(select(func.count(PaymentRegistry.id)).where(*filters)) or 0
    items = list(
        db.scalars(
            select(PaymentRegistry)
            .where(*filters)
            .options(*_registry_options())
            .order_by(PaymentRegistry.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        ).all()
    )
    return items, total


def get_registry(db: Session, registry_id: int) -> PaymentRegistry:
    """Fetch a registry with its payment lines."""
    registry = db.scalar(
        select(PaymentRegistry).where(PaymentRegistry.id == registry_id).options(*_registry_options())
    )
    if registry is None:
        raise NotFoundError("Реестр не найден")
    return registry


def create_registry(db: Session, user: User, payload: RegistryCreate) -> PaymentRegistry:
    """Build a registry from approved claims of one organization and period.

    A claim is eligible when it is in ``FINANCE_APPROVED``, has the requested payment type,
    belongs to the organization and its finance approval date falls inside the period. Each
    claim may appear in only one registry.

    Args:
        db: Database session.
        user: Financier creating the registry.
        payload: Registry parameters.

    Returns:
        Persisted registry with payment lines.

    Raises:
        NotFoundError: If the organization does not exist.
        RegistryConflictError: If no eligible claims are found.
    """
    organization = db.get(MedicalOrganization, payload.medical_organization_id)
    if organization is None:
        raise NotFoundError("Медицинская организация не найдена")

    period_start = datetime.combine(payload.period_start, datetime.min.time(), tzinfo=timezone.utc)
    period_end = datetime.combine(payload.period_end, datetime.max.time(), tzinfo=timezone.utc)

    claims = list(
        db.scalars(
            select(Claim)
            .where(
                Claim.status == ClaimStatus.FINANCE_APPROVED,
                Claim.payment_type == payload.payment_type,
                Claim.medical_organization_id == payload.medical_organization_id,
                Claim.financed_at.is_not(None),
                Claim.financed_at >= period_start,
                Claim.financed_at <= period_end,
            )
            .options(selectinload(Claim.payments))
            .order_by(Claim.id.asc())
        ).all()
    )

    eligible: list[Claim] = []
    total = Decimal("0.00")
    for claim in claims:
        payment = claim.payments[0] if claim.payments else None
        if payment is None or payment.registry_id is not None:
            continue
        eligible.append(claim)
        total += Decimal(claim.approved_amount or payment.amount)

    if not eligible:
        raise RegistryConflictError("Нет одобренных к оплате заявок за выбранный период")

    registry = PaymentRegistry(
        number=f"TMP-{uuid4().hex[:20]}",
        medical_organization_id=payload.medical_organization_id,
        payment_type=payload.payment_type,
        period_start=payload.period_start,
        period_end=payload.period_end,
        status=RegistryStatus.DRAFT,
        total_amount=total,
        comment=(payload.comment or "").strip() or None,
        created_by_id=user.id,
    )
    db.add(registry)
    db.flush()
    registry.number = build_registry_number(registry.id, registry.created_at)

    for claim in eligible:
        payment = claim.payments[0]
        payment.registry_id = registry.id
        payment.amount = Decimal(claim.approved_amount or payment.amount)

    db.commit()
    return get_registry(db, registry.id)


def advance_status(db: Session, registry: PaymentRegistry, target: RegistryStatus) -> PaymentRegistry:
    """Move a registry through ``DRAFT → SENT → PAID``.

    Marking the registry as paid also closes the related claims and payments.

    Args:
        db: Database session.
        registry: Registry to update.
        target: Requested target status.

    Returns:
        Updated registry.

    Raises:
        RegistryConflictError: If the transition is not allowed.
    """
    allowed: dict[RegistryStatus, set[RegistryStatus]] = {
        RegistryStatus.DRAFT: {RegistryStatus.SENT, RegistryStatus.PAID},
        RegistryStatus.SENT: {RegistryStatus.PAID},
        RegistryStatus.PAID: set(),
    }
    if target not in allowed[registry.status]:
        raise RegistryConflictError(
            f"Нельзя перевести реестр из {registry.status.value} в {target.value}",
        )

    registry.status = target
    now = datetime.now(timezone.utc)
    if target is RegistryStatus.SENT:
        for payment in registry.payments:
            payment.status = PaymentStatus.SENT
    if target is RegistryStatus.PAID:
        for payment in registry.payments:
            payment.status = PaymentStatus.PAID
            payment.paid_at = now
            claim = payment.claim
            claim.status = ClaimStatus.PAID
            claim.paid_at = now
    db.commit()
    return get_registry(db, registry.id)


def _column_letter(index: int) -> str:
    """Return the Excel column letter for a 1-based index."""
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def _text_cell(reference: str, value: str, style: int = 0) -> str:
    """Render an inline-string spreadsheet cell."""
    style_attr = f' s="{style}"' if style else ""
    return (
        f'<c r="{reference}" t="inlineStr"{style_attr}>'
        f"<is><t>{escape(value)}</t></is></c>"
    )


def _number_cell(reference: str, value: Decimal, style: int = 0) -> str:
    """Render a numeric spreadsheet cell."""
    style_attr = f' s="{style}"' if style else ""
    return f'<c r="{reference}"{style_attr}><v>{value:.2f}</v></c>'


def export_registry(registry: PaymentRegistry) -> tuple[bytes, str]:
    """Render a registry as an XLSX workbook using only the standard library.

    The generator writes the minimal SpreadsheetML package (workbook, styles and one
    worksheet) so the export has no third-party runtime dependency.

    Args:
        registry: Registry to export.

    Returns:
        Tuple of ``(file_bytes, file_name)``.
    """
    header_row = 6
    rows: list[str] = []

    def add_row(row_number: int, content: str) -> None:
        rows.append(f'<row r="{row_number}">{content}</row>')

    add_row(1, _text_cell("A1", f"Реестр {registry.number}", style=1))
    add_row(2, _text_cell("A2", f"Медицинская организация: {registry.medical_organization.name}"))
    add_row(3, _text_cell("A3", f"Период: {registry.period_start:%d.%m.%Y} — {registry.period_end:%d.%m.%Y}"))
    payment_label = "авансовая" if registry.payment_type.value == "ADVANCE" else "фактовая"
    add_row(4, _text_cell("A4", f"Тип оплаты: {payment_label}"))

    headers = ["№ заявки", "Пациент", "Сумма, ₽", "Тип оплаты", "Статус"]
    add_row(
        header_row,
        "".join(
            _text_cell(f"{_column_letter(index)}6", header, style=2)
            for index, header in enumerate(headers, start=1)
        ),
    )

    for offset, payment in enumerate(registry.payments, start=1):
        claim = payment.claim
        row = header_row + offset
        cells = [
            _text_cell(f"A{row}", claim.number if claim else ""),
            _text_cell(f"B{row}", claim.author.full_name if claim and claim.author else ""),
            _number_cell(f"C{row}", Decimal(payment.amount)),
            _text_cell(
                f"D{row}",
                "Авансовая" if payment.payment_type.value == "ADVANCE" else "Фактовая",
            ),
            _text_cell(f"E{row}", payment.status.value),
        ]
        add_row(row, "".join(cells))

    total_row = header_row + len(registry.payments) + 1
    add_row(
        total_row,
        _text_cell(f"A{total_row}", "Итого", style=3)
        + _number_cell(f"C{total_row}", Decimal(registry.total_amount), style=3),
    )

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="20" customWidth="1"/>'
        '<col min="2" max="2" width="34" customWidth="1"/>'
        '<col min="3" max="3" width="16" customWidth="1"/>'
        '<col min="4" max="4" width="16" customWidth="1"/>'
        '<col min="5" max="5" width="14" customWidth="1"/></cols>'
        f"<sheetData>{''.join(rows)}</sheetData></worksheet>"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>"
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Реестр" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )

    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="4">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="14"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="2"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="4">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        "</cellXfs>"
        "</styleSheet>"
    )

    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook_xml)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/styles.xml", styles_xml)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buffer.getvalue(), f"{registry.number}.xlsx"
