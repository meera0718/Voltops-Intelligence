"""phase7_governance_and_reports

Revision ID: c3a9d812e4f0
Revises: ff2e31b37c6c
Create Date: 2026-12-23 16:50:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c3a9d812e4f0"
down_revision = "ff2e31b37c6c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("organizations", sa.Column("settings_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "report_history",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("report_type", sa.String(length=64), nullable=False),
        sa.Column("report_format", sa.String(length=16), nullable=False),
        sa.Column("filters_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_report_history_created_at"), "report_history", ["created_at"], unique=False)
    op.create_index(op.f("ix_report_history_organization_id"), "report_history", ["organization_id"], unique=False)
    op.create_index(op.f("ix_report_history_report_type"), "report_history", ["report_type"], unique=False)
    op.create_index(op.f("ix_report_history_user_id"), "report_history", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_report_history_user_id"), table_name="report_history")
    op.drop_index(op.f("ix_report_history_report_type"), table_name="report_history")
    op.drop_index(op.f("ix_report_history_organization_id"), table_name="report_history")
    op.drop_index(op.f("ix_report_history_created_at"), table_name="report_history")
    op.drop_table("report_history")
    op.drop_column("users", "last_login_at")
    op.drop_column("organizations", "settings_json")
