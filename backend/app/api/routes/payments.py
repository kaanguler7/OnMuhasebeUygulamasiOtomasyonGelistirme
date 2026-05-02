from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import CompanyUser, Counterparty, Currency, Payment, PaymentMethod
from app.schemas.payment import PaymentCreate, PaymentOut
from app.services.audit import record_audit_log
from app.services.reference_data import get_reference


router = APIRouter()


def _normalize_payment_method_code(raw_value: str) -> str:
    normalized = raw_value.strip().lower().replace(" ", "_")
    aliases = {
        "nakit": "cash",
        "cash": "cash",
        "kart": "card",
        "card": "card",
        "kredi_karti": "card",
        "havale": "bank_transfer",
        "eft": "bank_transfer",
        "bank_transfer": "bank_transfer",
        "banka_havalesi": "bank_transfer",
    }
    return aliases.get(normalized, "other")


@router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: PaymentCreate,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> PaymentOut:
    counterparty = db.get(Counterparty, payload.counterparty_id)
    if not counterparty or counterparty.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cari bulunamadı")

    currency = db.scalar(select(Currency).where(Currency.code == payload.currency_code))
    if not currency:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz para birimi")

    payment_method_code = _normalize_payment_method_code(payload.payment_method)
    try:
        payment_method = get_reference(db, PaymentMethod, payment_method_code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    payment = Payment(
        company_id=company_user.company_id,
        counterparty_id=payload.counterparty_id,
        currency_id=currency.id,
        payment_date=payload.payment_date,
        amount=payload.amount,
        payment_method_id=payment_method.id,
        reference_no=payload.reference_no,
        notes=payload.notes,
    )
    db.add(payment)
    db.commit()
    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
        entity_name="payment",
        entity_id=payment.id,
        action_code="create_payment",
        after=payload.model_dump(mode="json"),
    )
    db.commit()
    db.refresh(payment)
    return PaymentOut(
        id=payment.id,
        amount=payment.amount,
        payment_date=payment.payment_date,
        payment_method=payment_method.code,
    )
