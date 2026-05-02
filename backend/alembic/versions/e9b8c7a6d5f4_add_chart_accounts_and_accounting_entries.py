"""add_chart_accounts_and_accounting_entries

Revision ID: e9b8c7a6d5f4
Revises: a8f1e2c3d4b5
Create Date: 2026-04-28 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = "e9b8c7a6d5f4"
down_revision: Union[str, None] = "a8f1e2c3d4b5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ID_TYPE = sa.BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql").with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "chart_accounts",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("account_class", sa.String(length=80), nullable=False),
        sa.Column("account_group", sa.String(length=120), nullable=False),
        sa.Column("normal_balance", sa.String(length=10), nullable=False),
        sa.Column("is_postable", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(op.f("ix_chart_accounts_code"), "chart_accounts", ["code"], unique=True)

    op.create_table(
        "accounting_entries",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("company_id", ID_TYPE, nullable=False),
        sa.Column("document_id", ID_TYPE, nullable=True),
        sa.Column("entry_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("total_debit", sa.Numeric(18, 2), server_default=sa.text("0"), nullable=False),
        sa.Column("total_credit", sa.Numeric(18, 2), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_accounting_entries_document", "accounting_entries", ["document_id"], unique=False)
    op.create_index("ix_accounting_entries_status", "accounting_entries", ["company_id", "status"], unique=False)

    op.create_table(
        "accounting_entry_lines",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("entry_id", ID_TYPE, nullable=False),
        sa.Column("account_id", ID_TYPE, nullable=False),
        sa.Column("counterparty_id", ID_TYPE, nullable=True),
        sa.Column("document_line_item_id", ID_TYPE, nullable=True),
        sa.Column("line_no", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("debit", sa.Numeric(18, 2), server_default=sa.text("0"), nullable=False),
        sa.Column("credit", sa.Numeric(18, 2), server_default=sa.text("0"), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["chart_accounts.id"]),
        sa.ForeignKeyConstraint(["counterparty_id"], ["counterparties.id"]),
        sa.ForeignKeyConstraint(["document_line_item_id"], ["document_line_items.id"]),
        sa.ForeignKeyConstraint(["entry_id"], ["accounting_entries.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_accounting_entry_lines_account", "accounting_entry_lines", ["account_id"], unique=False)
    op.create_index(
        "ix_accounting_entry_lines_counterparty",
        "accounting_entry_lines",
        ["counterparty_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_accounting_entry_lines_counterparty", table_name="accounting_entry_lines")
    op.drop_index("ix_accounting_entry_lines_account", table_name="accounting_entry_lines")
    op.drop_table("accounting_entry_lines")
    op.drop_index("ix_accounting_entries_status", table_name="accounting_entries")
    op.drop_index("ix_accounting_entries_document", table_name="accounting_entries")
    op.drop_table("accounting_entries")
    op.drop_index(op.f("ix_chart_accounts_code"), table_name="chart_accounts")
    op.drop_table("chart_accounts")
