from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user
from app.models.all_models import (
    ARAPMovement,
    CompanyUser,
    Counterparty,
    CounterpartyType,
    Document,
    MovementDirection,
    PaymentStatus,
)
from app.schemas.counterparty import (
    CounterpartyCreate,
    CounterpartyDetailOut,
    CounterpartyMovementOut,
    CounterpartyOut,
)
from app.services.audit import record_audit_log
from app.services.reference_data import build_code_map


router = APIRouter()


@router.get("", response_model=list[CounterpartyOut])
def list_counterparties(
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[CounterpartyOut]:
    rows = db.scalars(
        select(Counterparty)
        .where(Counterparty.company_id == company_user.company_id)
        .order_by(Counterparty.legal_name.asc())
    ).all()
    return [CounterpartyOut.model_validate(row) for row in rows]


@router.post("", response_model=CounterpartyOut, status_code=status.HTTP_201_CREATED)
def create_counterparty(
    payload: CounterpartyCreate,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> CounterpartyOut:
    counterparty_type = db.scalar(
        select(CounterpartyType).where(CounterpartyType.code == payload.counterparty_type_code)
    )
    if not counterparty_type:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Gecersiz cari tipi")
    if payload.tax_id:
        existing = db.scalar(
            select(Counterparty).where(
                Counterparty.company_id == company_user.company_id,
                Counterparty.tax_id == payload.tax_id,
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ayni vergi numarasina sahip cari zaten mevcut",
            )
    row = Counterparty(
        company_id=company_user.company_id,
        counterparty_type_id=counterparty_type.id,
        legal_name=payload.legal_name,
        tax_id=payload.tax_id,
        tax_office=payload.tax_office,
        email=payload.email,
        phone=payload.phone,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cari kaydi benzersizlik kuralini ihlal ediyor",
        ) from exc
    record_audit_log(
        db,
        user_id=company_user.user_id,
        entity_name="counterparty",
        entity_id=row.id,
        action_code="create_counterparty",
        after=payload.model_dump(mode="json"),
    )
    db.commit()
    db.refresh(row)
    return CounterpartyOut.model_validate(row)


@router.get("/{counterparty_id}", response_model=CounterpartyDetailOut)
def get_counterparty(
    counterparty_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> CounterpartyDetailOut:
    counterparty = db.get(Counterparty, counterparty_id)
    if not counterparty or counterparty.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cari bulunamadi")

    unpaid_status = db.scalar(select(PaymentStatus).where(PaymentStatus.code == "unpaid"))
    direction_codes = build_code_map(db, MovementDirection)
    payment_status_codes = build_code_map(db, PaymentStatus)
    movements = db.scalars(
        select(ARAPMovement).where(ARAPMovement.counterparty_id == counterparty.id).order_by(ARAPMovement.id.desc())
    ).all()
    documents = db.scalars(
        select(Document).where(Document.counterparty_id == counterparty.id).order_by(Document.id.desc()).limit(10)
    ).all()
    open_balance = db.scalar(
        select(func.coalesce(func.sum(ARAPMovement.amount), 0)).where(
            ARAPMovement.counterparty_id == counterparty.id,
            ARAPMovement.payment_status_id == unpaid_status.id if unpaid_status else -1,
        )
    )

    return CounterpartyDetailOut(
        **CounterpartyOut.model_validate(counterparty).model_dump(),
        open_balance=Decimal(open_balance or 0),
        recent_documents=[
            {
                "id": doc.id,
                "document_number": doc.document_number,
                "grand_total": float(doc.grand_total) if doc.grand_total is not None else None,
            }
            for doc in documents
        ],
        movements=[
            CounterpartyMovementOut(
                id=item.id,
                direction=direction_codes.get(item.direction_id, "debit"),
                amount=item.amount,
                due_date=item.due_date,
                payment_status=payment_status_codes.get(item.payment_status_id, "unknown"),
            )
            for item in movements
        ],
    )


@router.get("/{counterparty_id}/movements", response_model=list[CounterpartyMovementOut])
def list_movements(
    counterparty_id: int,
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> list[CounterpartyMovementOut]:
    counterparty = db.get(Counterparty, counterparty_id)
    if not counterparty or counterparty.company_id != company_user.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cari bulunamadi")

    direction_codes = build_code_map(db, MovementDirection)
    payment_status_codes = build_code_map(db, PaymentStatus)
    rows = db.scalars(select(ARAPMovement).where(ARAPMovement.counterparty_id == counterparty_id)).all()
    return [
        CounterpartyMovementOut(
            id=item.id,
            direction=direction_codes.get(item.direction_id, "debit"),
            amount=item.amount,
            due_date=item.due_date,
            payment_status=payment_status_codes.get(item.payment_status_id, "unknown"),
        )
        for item in rows
    ]
