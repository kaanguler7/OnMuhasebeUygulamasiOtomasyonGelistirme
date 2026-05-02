from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, Date, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.db_types import ID_TYPE
from app.models.mixins import TimestampMixin


class ChartAccount(TimestampMixin, Base):
    __tablename__ = "chart_accounts"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    account_class: Mapped[str] = mapped_column(String(80))
    account_group: Mapped[str] = mapped_column(String(120))
    normal_balance: Mapped[str] = mapped_column(String(10))
    is_postable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class CounterpartyAccount(TimestampMixin, Base):
    __tablename__ = "counterparty_accounts"
    __table_args__ = (
        UniqueConstraint(
            "counterparty_id",
            "parent_account_id",
            name="uq_counterparty_accounts_parent",
        ),
        Index("ix_counterparty_accounts_company_parent", "company_id", "parent_account_id"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    counterparty_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparties.id"))
    parent_account_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("chart_accounts.id"))
    account_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("chart_accounts.id"), unique=True)

    parent_account: Mapped["ChartAccount"] = relationship(foreign_keys=[parent_account_id])
    account: Mapped["ChartAccount"] = relationship(foreign_keys=[account_id])


class ARAPMovement(TimestampMixin, Base):
    __tablename__ = "ar_ap_movements"
    __table_args__ = (Index("ix_ar_ap_movements_counterparty_status", "counterparty_id", "payment_status_id"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    counterparty_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparties.id"))
    source_document_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("documents.id"), nullable=True
    )
    direction_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("movement_directions.id"))
    currency_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("currencies.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    payment_status_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("payment_statuses.id"))


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    counterparty_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparties.id"))
    currency_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("currencies.id"))
    payment_date: Mapped[date] = mapped_column(Date)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    payment_method_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("payment_methods.id"))
    reference_no: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)


class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"
    __table_args__ = (
        UniqueConstraint("payment_id", "ar_ap_movement_id", name="uq_payment_allocations_pair"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    payment_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("payments.id"))
    ar_ap_movement_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("ar_ap_movements.id"))
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))


class AccountingEntry(TimestampMixin, Base):
    __tablename__ = "accounting_entries"
    __table_args__ = (
        Index("ix_accounting_entries_document", "document_id"),
        Index("ix_accounting_entries_status", "company_id", "status"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    document_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("documents.id"), nullable=True
    )
    entry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="draft")
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    total_debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    total_credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))

    lines: Mapped[list["AccountingEntryLine"]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
    )


class AccountingEntryLine(Base):
    __tablename__ = "accounting_entry_lines"
    __table_args__ = (
        Index("ix_accounting_entry_lines_account", "account_id"),
        Index("ix_accounting_entry_lines_counterparty", "counterparty_id"),
    )

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("accounting_entries.id"))
    account_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("chart_accounts.id"))
    counterparty_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("counterparties.id"), nullable=True
    )
    document_line_item_id: Mapped[int | None] = mapped_column(
        ID_TYPE, ForeignKey("document_line_items.id"), nullable=True
    )
    line_no: Mapped[int] = mapped_column()
    description: Mapped[str] = mapped_column(String(500))
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))

    entry: Mapped["AccountingEntry"] = relationship(back_populates="lines")
    account: Mapped["ChartAccount"] = relationship()
