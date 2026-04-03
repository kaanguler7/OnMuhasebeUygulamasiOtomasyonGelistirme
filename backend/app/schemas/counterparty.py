from datetime import date
from decimal import Decimal

from pydantic import BaseModel, EmailStr


class CounterpartyCreate(BaseModel):
    legal_name: str
    tax_id: str | None = None
    tax_office: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    counterparty_type_code: str = "vendor"


class CounterpartyOut(BaseModel):
    id: int
    legal_name: str
    tax_id: str | None
    tax_office: str | None
    email: EmailStr | None
    phone: str | None

    model_config = {"from_attributes": True}


class CounterpartyMovementOut(BaseModel):
    id: int
    direction: str
    amount: Decimal
    due_date: date | None
    payment_status: str


class CounterpartyDetailOut(CounterpartyOut):
    open_balance: Decimal
    recent_documents: list[dict]
    movements: list[CounterpartyMovementOut]

