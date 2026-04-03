from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class PaymentCreate(BaseModel):
    counterparty_id: int
    currency_code: str = "TRY"
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_no: str | None = None
    notes: str | None = None


class PaymentOut(BaseModel):
    id: int
    amount: Decimal
    payment_date: date
    payment_method: str

    model_config = {"from_attributes": True}

