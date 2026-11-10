"""Спринт 2–3: workflow поля заявки и уведомления.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-31

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CLAIM_STATUSES = (
    "DRAFT",
    "SUBMITTED",
    "POLICY_CHECK_OK",
    "MEDICAL_REVIEW",
    "APPROVED",
    "REJECTED",
    "FINANCE_REVIEW",
    "FINANCE_APPROVED",
    "PAID",
)
STATUS_LIST = ", ".join(f"'{value}'" for value in CLAIM_STATUSES)


def upgrade() -> None:
    with op.batch_alter_table("claims", schema=None) as batch_op:
        batch_op.add_column(sa.Column("assigned_operator_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("assigned_doctor_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("policy_checked_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("policy_check_comment", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("medical_decision_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("medical_comment", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("approved_amount", sa.Numeric(14, 2), nullable=True))
        batch_op.add_column(sa.Column("finance_comment", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("financed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key(
            batch_op.f("fk_claims_assigned_operator_id_users"),
            "users",
            ["assigned_operator_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_claims_assigned_doctor_id_users"),
            "users",
            ["assigned_doctor_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.drop_constraint("status_valid", type_="check")
        batch_op.create_check_constraint("status_valid", f"status IN ({STATUS_LIST})")

    with op.batch_alter_table("claim_status_history", schema=None) as batch_op:
        batch_op.drop_constraint("from_status_valid", type_="check")
        batch_op.drop_constraint("to_status_valid", type_="check")
        batch_op.create_check_constraint(
            "from_status_valid",
            f"from_status IS NULL OR from_status IN ({STATUS_LIST})",
        )
        batch_op.create_check_constraint("to_status_valid", f"to_status IN ({STATUS_LIST})")

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=True),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["claim_id"], ["claims.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("notifications", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_notifications_user_id"), ["user_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_notifications_claim_id"), ["claim_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_notifications_is_read"), ["is_read"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("notifications", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_notifications_is_read"))
        batch_op.drop_index(batch_op.f("ix_notifications_claim_id"))
        batch_op.drop_index(batch_op.f("ix_notifications_user_id"))
    op.drop_table("notifications")

    old_statuses = (
        "DRAFT",
        "SUBMITTED",
        "POLICY_CHECK_OK",
        "MEDICAL_REVIEW",
        "APPROVED",
        "REJECTED",
        "FINANCE_REVIEW",
        "PAID",
    )
    old_list = ", ".join(f"'{value}'" for value in old_statuses)

    with op.batch_alter_table("claim_status_history", schema=None) as batch_op:
        batch_op.drop_constraint("from_status_valid", type_="check")
        batch_op.drop_constraint("to_status_valid", type_="check")
        batch_op.create_check_constraint(
            "from_status_valid",
            f"from_status IS NULL OR from_status IN ({old_list})",
        )
        batch_op.create_check_constraint("to_status_valid", f"to_status IN ({old_list})")

    with op.batch_alter_table("claims", schema=None) as batch_op:
        batch_op.drop_constraint("status_valid", type_="check")
        batch_op.create_check_constraint("status_valid", f"status IN ({old_list})")
        batch_op.drop_constraint(batch_op.f("fk_claims_assigned_doctor_id_users"), type_="foreignkey")
        batch_op.drop_constraint(batch_op.f("fk_claims_assigned_operator_id_users"), type_="foreignkey")
        batch_op.drop_column("paid_at")
        batch_op.drop_column("financed_at")
        batch_op.drop_column("finance_comment")
        batch_op.drop_column("approved_amount")
        batch_op.drop_column("medical_comment")
        batch_op.drop_column("medical_decision_at")
        batch_op.drop_column("policy_check_comment")
        batch_op.drop_column("policy_checked_at")
        batch_op.drop_column("assigned_doctor_id")
        batch_op.drop_column("assigned_operator_id")
