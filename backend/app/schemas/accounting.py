from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ChartAccountOut(BaseModel):
    code: str
    name: str
    account_class: str
    account_group: str
    normal_balance: str
    is_postable: bool
    is_active: bool


class AccountPlanSummaryItem(BaseModel):
    code: str
    name: str
    meaning: str
    account_class: str
    account_group: str
    normal_balance: str
    total_debit: Decimal = Decimal("0.00")
    total_credit: Decimal = Decimal("0.00")
    income_total: Decimal = Decimal("0.00")
    expense_total: Decimal = Decimal("0.00")
    net_balance: Decimal = Decimal("0.00")
    document_count: int = 0
    documents: list["AccountPlanDocument"] = Field(default_factory=list)


class AccountPlanDocument(BaseModel):
    id: int
    document_number: str | None
    issue_date: date | None
    created_at: datetime
    counterparty_name: str | None
    grand_total: Decimal | None
    line_debit: Decimal = Decimal("0.00")
    line_credit: Decimal = Decimal("0.00")


class AccountPlanSummary(BaseModel):
    start_date: date
    end_date: date
    date_basis: str
    date_basis_label: str
    period_label: str
    total_income: Decimal = Decimal("0.00")
    total_expense: Decimal = Decimal("0.00")
    net_result: Decimal = Decimal("0.00")
    total_debit: Decimal = Decimal("0.00")
    total_credit: Decimal = Decimal("0.00")
    account_count: int = 0
    active_account_count: int = 0
    items: list[AccountPlanSummaryItem]
