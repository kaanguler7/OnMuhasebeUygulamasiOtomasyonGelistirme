"""add_counterparty_account_links

Revision ID: f1e2d3c4b5a6
Revises: e9b8c7a6d5f4
Create Date: 2026-04-28 13:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = "f1e2d3c4b5a6"
down_revision: Union[str, None] = "e9b8c7a6d5f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ID_TYPE = sa.BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql").with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "counterparty_accounts",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("company_id", ID_TYPE, nullable=False),
        sa.Column("counterparty_id", ID_TYPE, nullable=False),
        sa.Column("parent_account_id", ID_TYPE, nullable=False),
        sa.Column("account_id", ID_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["chart_accounts.id"]),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["counterparty_id"], ["counterparties.id"]),
        sa.ForeignKeyConstraint(["parent_account_id"], ["chart_accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id"),
        sa.UniqueConstraint(
            "counterparty_id",
            "parent_account_id",
            name="uq_counterparty_accounts_parent",
        ),
    )
    op.create_index(
        "ix_counterparty_accounts_company_parent",
        "counterparty_accounts",
        ["company_id", "parent_account_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_counterparty_accounts_company_parent", table_name="counterparty_accounts")
    op.drop_table("counterparty_accounts")
