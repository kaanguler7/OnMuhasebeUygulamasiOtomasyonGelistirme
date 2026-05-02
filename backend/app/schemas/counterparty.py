from datetime import date
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class CounterpartyCreate(BaseModel):
    legal_name: str
    tax_id: str | None = None
    tax_office: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    counterparty_type_code: str = "vendor"


class CounterpartyAccountOut(BaseModel):
    code: str
    name: str
    parent_code: str


class CounterpartyOut(BaseModel):
    id: int
    legal_name: str
    tax_id: str | None
    tax_office: str | None
    email: EmailStr | None
    phone: str | None
    counterparty_type: str
    counterparty_type_label: str
    accounts: list[CounterpartyAccountOut] = Field(default_factory=list)
    open_balance: Decimal = Decimal("0.00")
    open_balance_direction: str | None = None
    document_count: int = 0
    unpaid_document_count: int = 0
    last_document_date: date | None = None

    model_config = {"from_attributes": True}


class CounterpartyRecentDocumentOut(BaseModel):
    id: int
    document_number: str | None
    issue_date: date | None
    document_type: str
    document_status: str
    grand_total: Decimal | None
    currency: str
    account_codes: list[str] = Field(default_factory=list)


class CounterpartyMovementOut(BaseModel):
    id: int
    direction: str
    amount: Decimal
    currency: str
    due_date: date | None
    payment_status: str
    source_document_id: int | None
    document_number: str | None
    document_date: date | None


class CounterpartyDetailOut(CounterpartyOut):
    recent_documents: list[CounterpartyRecentDocumentOut]
    movements: list[CounterpartyMovementOut]
