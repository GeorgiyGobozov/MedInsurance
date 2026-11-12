"""Populate the database with realistic operational data.

The script is intended for local development and demonstration environments. It creates
one account per role, two clinics, policies and a set of claims covering every workflow
status, together with notifications, payments and payment registries.

Usage (from ``backend/`` with the virtual environment activated and migrations applied)::

    python -m scripts.seed_demo
    python -m scripts.seed_demo --reset   # delete seeded rows first

The script is idempotent: users, clinics and policies are updated in place and the claims
are only created when the patient has no claims yet.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.claim import Claim, ClaimFile, ClaimStatusHistory
from app.models.enums import (
    ClaimHistoryAction,
    ClaimStatus,
    PaymentStatus,
    PaymentType,
    PolicyStatus,
    RegistryStatus,
    RoleCode,
)
from app.models.notification import Notification
from app.models.payment import Payment, PaymentRegistry
from app.models.policy import Policy
from app.models.user import MedicalOrganization, Role, User

DEFAULT_PASSWORD = "Passw0rd!"

ROLE_TITLES: dict[str, tuple[str, str]] = {
    RoleCode.PATIENT.value: ("Пациент", "Застрахованное лицо"),
    RoleCode.OPERATOR.value: ("Оператор", "Сотрудник страховой компании"),
    RoleCode.DOCTOR.value: ("Врач-эксперт", "Медицинский эксперт"),
    RoleCode.FINANCIER.value: ("Финансист", "Финансовый сотрудник"),
    RoleCode.ADMIN.value: ("Администратор", "Администратор системы"),
}


class SeedUser(TypedDict):
    """Description of an account created by the seed."""

    email: str
    full_name: str
    role: RoleCode


SEED_USERS: tuple[SeedUser, ...] = (
    {
        "email": "admin@medinsurance.ru",
        "full_name": "Соколова Анна Викторовна",
        "role": RoleCode.ADMIN,
    },
    {
        "email": "operator@medinsurance.ru",
        "full_name": "Орлова Ольга Сергеевна",
        "role": RoleCode.OPERATOR,
    },
    {
        "email": "doctor@medinsurance.ru",
        "full_name": "Верещагин Виктор Павлович",
        "role": RoleCode.DOCTOR,
    },
    {
        "email": "financier@medinsurance.ru",
        "full_name": "Фомина Фаина Игоревна",
        "role": RoleCode.FINANCIER,
    },
    {
        "email": "patient@medinsurance.ru",
        "full_name": "Петров Пётр Петрович",
        "role": RoleCode.PATIENT,
    },
)

ORGANIZATIONS: tuple[dict[str, str], ...] = (
    {
        "name": "Клиника «Северное здоровье»",
        "inn": "7701234567",
        "address": "г. Москва, ул. Лесная, 12",
        "contact_email": "registry@north-health.ru",
    },
    {
        "name": "Медицинский центр «Вита»",
        "inn": "5029876543",
        "address": "г. Москва, Ленинский проспект, 84",
        "contact_email": "billing@vita-med.ru",
    },
)

CLAIM_SCENARIOS: tuple[dict[str, object], ...] = (
    {
        "status": ClaimStatus.DRAFT,
        "service": "Консультация кардиолога, ЭКГ",
        "diagnosis": "I10",
        "requested": "4500.00",
        "days_ago": 1,
    },
    {
        "status": ClaimStatus.SUBMITTED,
        "service": "Гастроскопия диагностическая",
        "diagnosis": "K29.7",
        "requested": "7800.00",
        "days_ago": 2,
    },
    {
        "status": ClaimStatus.POLICY_CHECK_OK,
        "service": "МРТ головного мозга",
        "diagnosis": "G43.9",
        "requested": "12500.00",
        "days_ago": 4,
    },
    {
        "status": ClaimStatus.MEDICAL_REVIEW,
        "service": "Лечение кариеса, два зуба",
        "diagnosis": "K02.9",
        "requested": "9600.00",
        "days_ago": 5,
    },
    {
        "status": ClaimStatus.APPROVED,
        "service": "Курс восстановительной терапии",
        "diagnosis": "M54.5",
        "requested": "21000.00",
        "approved": "19500.00",
        "days_ago": 7,
    },
    {
        "status": ClaimStatus.REJECTED,
        "service": "Косметологическая процедура",
        "diagnosis": "L57.0",
        "requested": "14000.00",
        "days_ago": 9,
        "reject_reason": "Услуга не входит в программу добровольного медицинского страхования",
    },
    {
        "status": ClaimStatus.FINANCE_REVIEW,
        "service": "Комплекс лабораторных анализов",
        "diagnosis": "R53",
        "requested": "5400.00",
        "approved": "5400.00",
        "days_ago": 6,
    },
    {
        "status": ClaimStatus.FINANCE_APPROVED,
        "service": "УЗИ органов брюшной полости",
        "diagnosis": "K76.0",
        "requested": "3200.00",
        "approved": "3200.00",
        "payment_type": PaymentType.ACTUAL,
        "days_ago": 8,
    },
    {
        "status": ClaimStatus.PAID,
        "service": "Приём терапевта, первичный",
        "diagnosis": "J06.9",
        "requested": "2800.00",
        "approved": "2800.00",
        "payment_type": PaymentType.ACTUAL,
        "days_ago": 14,
    },
)


def seed_roles(db: Session) -> None:
    """Insert or update the five role reference rows.

    Args:
        db: Database session.
    """
    for code, (title, description) in ROLE_TITLES.items():
        role = db.scalar(select(Role).where(Role.code == code))
        if role is None:
            db.add(Role(code=code, title=title, description=description))
        else:
            role.title = title
            role.description = description
    db.commit()


def seed_users(db: Session) -> dict[str, User]:
    """Create one account per role.

    Args:
        db: Database session.

    Returns:
        Mapping ``role code -> user``.
    """
    users: dict[str, User] = {}
    password_hash = hash_password(DEFAULT_PASSWORD)
    for seed in SEED_USERS:
        user = db.scalar(select(User).where(User.email == seed["email"]))
        if user is None:
            user = User(
                email=seed["email"],
                full_name=seed["full_name"],
                hashed_password=password_hash,
                role=seed["role"],
                is_active=True,
            )
            db.add(user)
        else:
            user.full_name = seed["full_name"]
            user.role = seed["role"]
            user.is_active = True
        users[seed["role"].value] = user
    db.commit()
    for user in users.values():
        db.refresh(user)
    return users


def seed_organizations(db: Session) -> list[MedicalOrganization]:
    """Create the clinic directory."""
    organizations: list[MedicalOrganization] = []
    for definition in ORGANIZATIONS:
        organization = db.scalar(
            select(MedicalOrganization).where(MedicalOrganization.inn == definition["inn"])
        )
        if organization is None:
            organization = MedicalOrganization(**definition, is_active=True)
            db.add(organization)
        else:
            organization.name = definition["name"]
            organization.address = definition["address"]
            organization.contact_email = definition["contact_email"]
            organization.is_active = True
        organizations.append(organization)
    db.commit()
    for organization in organizations:
        db.refresh(organization)
    return organizations


def seed_policies(db: Session, patient: User) -> list[Policy]:
    """Create an active and an expired policy for the patient."""
    today = date.today()
    definitions = (
        {
            "number": "POL-2026-000145",
            "program_name": "ДМС «Стандарт»",
            "valid_from": today - timedelta(days=120),
            "valid_to": today + timedelta(days=245),
            "coverage_limit": Decimal("500000.00"),
            "status": PolicyStatus.ACTIVE,
        },
        {
            "number": "POL-2025-000067",
            "program_name": "ДМС «Премиум»",
            "valid_from": today - timedelta(days=430),
            "valid_to": today - timedelta(days=65),
            "coverage_limit": Decimal("1000000.00"),
            "status": PolicyStatus.EXPIRED,
        },
    )

    policies: list[Policy] = []
    for definition in definitions:
        policy = db.scalar(select(Policy).where(Policy.number == definition["number"]))
        if policy is None:
            policy = Policy(
                patient_id=patient.id,
                insurance_company="MedInsurance",
                used_amount=Decimal("0.00"),
                **definition,
            )
            db.add(policy)
        policies.append(policy)
    db.commit()
    for policy in policies:
        db.refresh(policy)
    return policies


def _timestamp(days_ago: int, hour: int = 10) -> datetime:
    """Return an aware UTC timestamp relative to now."""
    moment = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return moment.replace(hour=hour, minute=15, second=0, microsecond=0)


def _add_history(
    db: Session,
    claim: Claim,
    user_id: int | None,
    from_status: ClaimStatus | None,
    to_status: ClaimStatus,
    action: ClaimHistoryAction,
    comment: str,
    created_at: datetime,
) -> None:
    """Append a history record to a seeded claim."""
    db.add(
        ClaimStatusHistory(
            claim_id=claim.id,
            user_id=user_id,
            from_status=from_status,
            to_status=to_status,
            action=action,
            comment=comment,
            created_at=created_at,
        )
    )


def seed_claims(
    db: Session,
    users: dict[str, User],
    organizations: list[MedicalOrganization],
    policy: Policy,
) -> list[Claim]:
    """Create a claim for every workflow status with a matching audit trail."""
    patient = users[RoleCode.PATIENT.value]
    operator = users[RoleCode.OPERATOR.value]
    doctor = users[RoleCode.DOCTOR.value]
    financier = users[RoleCode.FINANCIER.value]

    existing = db.scalar(select(Claim).where(Claim.author_id == patient.id))
    if existing is not None:
        return list(db.scalars(select(Claim).where(Claim.author_id == patient.id)).all())

    claims: list[Claim] = []
    for index, scenario in enumerate(CLAIM_SCENARIOS):
        status = scenario["status"]
        assert isinstance(status, ClaimStatus)
        created = _timestamp(int(scenario["days_ago"]), hour=9 + index % 6)
        approved = scenario.get("approved")
        payment_type = scenario.get("payment_type")

        claim = Claim(
            number="TMP-SEED",
            author_id=patient.id,
            policy_id=policy.id,
            medical_organization_id=organizations[index % len(organizations)].id,
            service_description=str(scenario["service"]),
            diagnosis=str(scenario["diagnosis"]),
            requested_amount=Decimal(str(scenario["requested"])),
            approved_amount=Decimal(str(approved)) if approved is not None else None,
            payment_type=payment_type if isinstance(payment_type, PaymentType) else None,
            status=status,
            comment=None,
            created_at=created,
            updated_at=created,
        )

        if status is not ClaimStatus.DRAFT:
            claim.submitted_at = created + timedelta(hours=2)
        if status in {
            ClaimStatus.POLICY_CHECK_OK,
            ClaimStatus.MEDICAL_REVIEW,
            ClaimStatus.APPROVED,
            ClaimStatus.FINANCE_REVIEW,
            ClaimStatus.FINANCE_APPROVED,
            ClaimStatus.PAID,
            ClaimStatus.REJECTED,
        }:
            claim.policy_checked_at = created + timedelta(hours=5)
            claim.assigned_operator_id = operator.id
        if status in {
            ClaimStatus.MEDICAL_REVIEW,
            ClaimStatus.APPROVED,
            ClaimStatus.FINANCE_REVIEW,
            ClaimStatus.FINANCE_APPROVED,
            ClaimStatus.PAID,
        }:
            claim.medical_decision_at = created + timedelta(days=1)
            claim.assigned_doctor_id = doctor.id
        if status in {ClaimStatus.FINANCE_REVIEW, ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID}:
            claim.financed_at = created + timedelta(days=2)
            claim.finance_comment = "Сумма согласована с учётом программы ДМС"
        if status is ClaimStatus.PAID:
            claim.paid_at = created + timedelta(days=4)

        if status is ClaimStatus.REJECTED:
            claim.policy_check_comment = str(scenario["reject_reason"])
            claim.medical_comment = None

        db.add(claim)
        db.flush()
        claim.number = f"CLM-{created.year}-{claim.id:06d}"

        _add_history(
            db,
            claim,
            patient.id,
            None,
            ClaimStatus.DRAFT,
            ClaimHistoryAction.CREATED,
            "Черновик заявки создан",
            created,
        )
        if status is not ClaimStatus.DRAFT:
            _add_history(
                db,
                claim,
                patient.id,
                ClaimStatus.DRAFT,
                ClaimStatus.SUBMITTED,
                ClaimHistoryAction.STATUS_CHANGE,
                "Заявка отправлена на рассмотрение",
                claim.submitted_at or created,
            )
        if status is ClaimStatus.REJECTED:
            _add_history(
                db,
                claim,
                operator.id,
                ClaimStatus.SUBMITTED,
                ClaimStatus.REJECTED,
                ClaimHistoryAction.STATUS_CHANGE,
                str(scenario["reject_reason"]),
                claim.policy_checked_at or created,
            )
        elif status is not ClaimStatus.DRAFT and status is not ClaimStatus.SUBMITTED:
            _add_history(
                db,
                claim,
                operator.id,
                ClaimStatus.SUBMITTED,
                ClaimStatus.POLICY_CHECK_OK,
                ClaimHistoryAction.STATUS_CHANGE,
                "Полис проверен, лимиты подтверждены",
                claim.policy_checked_at or created,
            )
            if status in {
                ClaimStatus.MEDICAL_REVIEW,
                ClaimStatus.APPROVED,
                ClaimStatus.FINANCE_REVIEW,
                ClaimStatus.FINANCE_APPROVED,
                ClaimStatus.PAID,
            }:
                _add_history(
                    db,
                    claim,
                    doctor.id,
                    ClaimStatus.POLICY_CHECK_OK,
                    ClaimStatus.MEDICAL_REVIEW,
                    ClaimHistoryAction.STATUS_CHANGE,
                    "Заявка взята в медицинскую экспертизу",
                    claim.medical_decision_at or created,
                )
            if status in {
                ClaimStatus.APPROVED,
                ClaimStatus.FINANCE_REVIEW,
                ClaimStatus.FINANCE_APPROVED,
                ClaimStatus.PAID,
            }:
                _add_history(
                    db,
                    claim,
                    doctor.id,
                    ClaimStatus.MEDICAL_REVIEW,
                    ClaimStatus.APPROVED,
                    ClaimHistoryAction.STATUS_CHANGE,
                    "Медицинская экспертиза: одобрено",
                    claim.medical_decision_at or created,
                )
            if status in {ClaimStatus.FINANCE_REVIEW, ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID}:
                _add_history(
                    db,
                    claim,
                    financier.id,
                    ClaimStatus.APPROVED,
                    ClaimStatus.FINANCE_REVIEW,
                    ClaimHistoryAction.STATUS_CHANGE,
                    "Заявка принята в финансовый анализ",
                    claim.financed_at or created,
                )
            if status in {ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID}:
                _add_history(
                    db,
                    claim,
                    financier.id,
                    ClaimStatus.FINANCE_REVIEW,
                    ClaimStatus.FINANCE_APPROVED,
                    ClaimHistoryAction.STATUS_CHANGE,
                    "Сумма и тип оплаты согласованы",
                    claim.financed_at or created,
                )
            if status is ClaimStatus.PAID:
                _add_history(
                    db,
                    claim,
                    financier.id,
                    ClaimStatus.FINANCE_APPROVED,
                    ClaimStatus.PAID,
                    ClaimHistoryAction.STATUS_CHANGE,
                    "Реестр оплачен, заявка закрыта",
                    claim.paid_at or created,
                )

        if status in {ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID}:
            payment = Payment(
                claim_id=claim.id,
                payment_type=claim.payment_type or PaymentType.ACTUAL,
                amount=Decimal(str(approved or scenario["requested"])),
                status=PaymentStatus.PAID if status is ClaimStatus.PAID else PaymentStatus.PLANNED,
                paid_at=claim.paid_at,
            )
            db.add(payment)

        claims.append(claim)

    db.commit()
    for claim in claims:
        db.refresh(claim)
    return claims


def seed_registries(
    db: Session,
    users: dict[str, User],
    organizations: list[MedicalOrganization],
    claims: list[Claim],
) -> list[PaymentRegistry]:
    """Group financed claims into one sent and one paid registry."""
    financier = users[RoleCode.FINANCIER.value]
    patient = users[RoleCode.PATIENT.value]
    today = date.today()

    approved_claim = next(
        (claim for claim in claims if claim.status is ClaimStatus.FINANCE_APPROVED), None
    )
    paid_claim = next((claim for claim in claims if claim.status is ClaimStatus.PAID), None)
    if approved_claim is None or paid_claim is None:
        return []

    registries: list[PaymentRegistry] = []
    definitions = (
        {
            "claim": approved_claim,
            "organization": organizations[1],
            "status": RegistryStatus.SENT,
            "number": f"REG-{today.year}-000001",
            "period_start": today.replace(day=1),
        },
        {
            "claim": paid_claim,
            "organization": organizations[0],
            "status": RegistryStatus.PAID,
            "number": f"REG-{today.year}-000002",
            "period_start": today.replace(day=1) - timedelta(days=30),
        },
    )

    for definition in definitions:
        claim = definition["claim"]
        assert isinstance(claim, Claim)
        existing = db.scalar(
            select(PaymentRegistry).where(PaymentRegistry.number == definition["number"])
        )
        if existing is not None:
            registries.append(existing)
            continue

        payment = claim.payments[0]
        registry = PaymentRegistry(
            number=str(definition["number"]),
            medical_organization_id=definition["organization"].id,
            payment_type=claim.payment_type or PaymentType.ACTUAL,
            period_start=definition["period_start"],
            period_end=today,
            status=definition["status"],
            total_amount=Decimal(claim.approved_amount or payment.amount),
            created_by_id=financier.id,
        )
        db.add(registry)
        db.flush()
        payment.registry_id = registry.id
        payment.status = (
            PaymentStatus.PAID
            if definition["status"] is RegistryStatus.PAID
            else PaymentStatus.SENT
        )
        registries.append(registry)

    db.commit()
    for registry in registries:
        db.refresh(registry)

    # Keep the policy limit consistent with financed and paid claims.
    financed = sum(
        (
            Decimal(claim.approved_amount or 0)
            for claim in claims
            if claim.status in {ClaimStatus.FINANCE_APPROVED, ClaimStatus.PAID}
        ),
        Decimal("0.00"),
    )
    policy = paid_claim.policy
    if policy is not None:
        policy.used_amount = financed
        db.commit()

    # A couple of unread messages make the notification centre useful immediately.
    if not db.scalar(select(Notification).limit(1)):
        db.add_all(
            [
                Notification(
                    user_id=patient.id,
                    claim_id=paid_claim.id,
                    kind="paid",
                    title="Оплата произведена",
                    message=f"Заявка {paid_claim.number} оплачена медицинской организации.",
                    is_read=False,
                ),
                Notification(
                    user_id=users[RoleCode.FINANCIER.value].id,
                    claim_id=approved_claim.id,
                    kind="queue",
                    title="Заявка в финансовом согласовании",
                    message=f"Заявка {approved_claim.number} ожидает расчёта суммы.",
                    is_read=False,
                ),
            ]
        )
        db.commit()

    return registries


def reset_seed_data(db: Session) -> None:
    """Remove all rows created by the seed in foreign-key-safe order."""
    emails = [seed["email"] for seed in SEED_USERS]
    users = list(db.scalars(select(User).where(User.email.in_(emails))).all())
    user_ids = [user.id for user in users]

    db.query(Payment).filter(Payment.claim_id.in_(select(Claim.id))).delete(
        synchronize_session=False
    )
    db.query(PaymentRegistry).delete(synchronize_session=False)
    db.query(Notification).delete(synchronize_session=False)

    if user_ids:
        claims = list(db.scalars(select(Claim).where(Claim.author_id.in_(user_ids))).all())
        claim_ids = [claim.id for claim in claims]
        if claim_ids:
            db.query(ClaimStatusHistory).filter(
                ClaimStatusHistory.claim_id.in_(claim_ids)
            ).delete(synchronize_session=False)
            db.query(ClaimFile).filter(ClaimFile.claim_id.in_(claim_ids)).delete(
                synchronize_session=False
            )
            db.query(Claim).filter(Claim.id.in_(claim_ids)).delete(synchronize_session=False)

        db.query(Policy).filter(Policy.patient_id.in_(user_ids)).delete(synchronize_session=False)
        db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)

    db.commit()


def main() -> None:
    """Run the seed with an optional reset."""
    parser = argparse.ArgumentParser(description="Seed MedInsurance operational data")
    parser.add_argument("--reset", action="store_true", help="delete seeded rows before seeding")
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset_seed_data(db)
        seed_roles(db)
        users = seed_users(db)
        organizations = seed_organizations(db)
        policies = seed_policies(db, users[RoleCode.PATIENT.value])
        claims = seed_claims(db, users, organizations, policies[0])
        registries = seed_registries(db, users, organizations, claims)

        print("Данные загружены.")
        print(f"Пароль для всех учётных записей: {DEFAULT_PASSWORD}")
        for seed in SEED_USERS:
            print(f"  {seed['role'].value:<10} {seed['email']}")
        print(f"Полисы пациента: {', '.join(policy.number for policy in policies)}")
        print(f"Заявок: {len(claims)}; реестров: {len(registries)}")


if __name__ == "__main__":
    main()
