from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class DashboardLatestDocument(BaseModel):
    id: int
    document_number: str | None = None
    grand_total: Decimal | None = None
    document_status: str
    document_type: str
    issue_date: date | None = None
    counterparty_name: str | None = None
    currency: str
    created_at: datetime


class DashboardStatusBreakdownItem(BaseModel):
    code: str
    label: str
    count: int


class DashboardDailyTotal(BaseModel):
    date: date
    label: str
    income_total: Decimal = Decimal("0.00")
    expense_total: Decimal = Decimal("0.00")
    document_count: int = 0


class DashboardTopCounterparty(BaseModel):
    id: int
    legal_name: str
    total_amount: Decimal = Decimal("0.00")
    document_count: int = 0


class DashboardSummary(BaseModel):
    period_label: str
    pending_review_count: int
    failed_count: int
    uploaded_today_count: int
    approved_count: int
    total_documents: int
    total_income: Decimal = Decimal("0.00")
    total_expense: Decimal = Decimal("0.00")
    total_vat: Decimal = Decimal("0.00")
    net_cashflow: Decimal = Decimal("0.00")
    average_confidence_score: Decimal = Decimal("0.00")
    latest_documents: list[DashboardLatestDocument] = Field(default_factory=list)
    status_breakdown: list[DashboardStatusBreakdownItem] = Field(default_factory=list)
    daily_totals: list[DashboardDailyTotal] = Field(default_factory=list)
    top_counterparties: list[DashboardTopCounterparty] = Field(default_factory=list)
