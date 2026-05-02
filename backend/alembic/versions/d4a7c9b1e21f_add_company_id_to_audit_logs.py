"""add_company_id_to_audit_logs

Revision ID: d4a7c9b1e21f
Revises: c88afb4a3b26
Create Date: 2026-04-13 15:10:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


# revision identifiers, used by Alembic.
revision: str = "d4a7c9b1e21f"
down_revision: Union[str, None] = "c88afb4a3b26"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    column = sa.Column(
        "company_id",
        sa.BigInteger()
        .with_variant(mysql.BIGINT(unsigned=True), "mysql")
        .with_variant(sa.Integer(), "sqlite"),
        nullable=True,
    )
    bind = op.get_bind()

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("audit_logs", recreate="always") as batch_op:
            batch_op.add_column(column)
            batch_op.create_foreign_key(
                "fk_audit_logs_company_id_companies",
                "companies",
                ["company_id"],
                ["id"],
            )
            batch_op.create_index(op.f("ix_audit_logs_company_id"), ["company_id"], unique=False)
    else:
        op.add_column("audit_logs", column)
        op.create_foreign_key(
            "fk_audit_logs_company_id_companies",
            "audit_logs",
            "companies",
            ["company_id"],
            ["id"],
        )
        op.create_index(op.f("ix_audit_logs_company_id"), "audit_logs", ["company_id"], unique=False)

    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET company_id = entity_id
            WHERE entity_name = 'settings' AND company_id IS NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET company_id = (
                SELECT documents.company_id
                FROM documents
                WHERE documents.id = audit_logs.entity_id
            )
            WHERE entity_name = 'document' AND company_id IS NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET company_id = (
                SELECT counterparties.company_id
                FROM counterparties
                WHERE counterparties.id = audit_logs.entity_id
            )
            WHERE entity_name = 'counterparty' AND company_id IS NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET company_id = (
                SELECT payments.company_id
                FROM payments
                WHERE payments.id = audit_logs.entity_id
            )
            WHERE entity_name = 'payment' AND company_id IS NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET company_id = (
                SELECT company_users.company_id
                FROM company_users
                WHERE company_users.user_id = audit_logs.user_id
                  AND company_users.is_active = 1
                LIMIT 1
            )
            WHERE entity_name = 'auth' AND company_id IS NULL
            """
        )
    )


def downgrade() -> None:
    bind = op.get_bind()

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("audit_logs", recreate="always") as batch_op:
            batch_op.drop_index(op.f("ix_audit_logs_company_id"))
            batch_op.drop_constraint("fk_audit_logs_company_id_companies", type_="foreignkey")
            batch_op.drop_column("company_id")
    else:
        op.drop_index(op.f("ix_audit_logs_company_id"), table_name="audit_logs")
        op.drop_constraint("fk_audit_logs_company_id_companies", "audit_logs", type_="foreignkey")
        op.drop_column("audit_logs", "company_id")
